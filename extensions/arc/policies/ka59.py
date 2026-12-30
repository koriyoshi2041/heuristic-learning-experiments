import numpy as np
from collections import deque
from vision import parts
from functools import lru_cache
from itertools import permutations

D = (0, -32, 32, -1, 1)


def route(g):
    if (g == 13).any() and (g == 11).any():
        if len(list(parts(g, [14]))) == 1:
            yield from pulse(g)
        else:
            yield from relay(g)
        return
    if (g == 13).any():
        yield from hazard(g)
        return
    if (g == 11).any():
        if len(list(parts(g, [14]))) > 1:
            yield from mixed(g)
            return
        yield from crate(g)
        return
    actors = sorted(
        (y // 3 * 32 + x // 3, (w // 3, h // 3))
        for y, x, h, w, c, n in parts(g, [14])
        if w % 3 == h % 3 == 0
    )
    goals = sorted(
        ((y + 1) // 3 * 32 + (x + 1) // 3, ((w - 2) // 3, (h - 2) // 3))
        for y, x, h, w, c, n in parts(g, [4])
        if w % 3 == h % 3 == 2
    )
    if not actors or len(actors) != len(goals):
        return
    P, S = map(list, zip(*actors))
    N = range(len(S))

    def click(p):
        return 3 * (p % 32) + 1, 3 * (p // 32) + 1

    active = next(
        (
            i
            for i, p in enumerate(P)
            if 0
            in g[
                3 * (p // 32) : 3 * (p // 32 + S[i][1]),
                3 * (p % 32) : 3 * (p % 32 + S[i][0]),
            ]
        ),
        None,
    )
    walls = {
        j * 32 + i for j in range(21) for i in range(21) if g[3 * j + 1, 3 * i + 1] == 2
    }
    gap = {
        j * 32 + i
        for j in range(21)
        for i in range(21)
        if g[3 * j + 1, 3 * i + 1] == 15
    }

    @lru_cache(None)
    def area(i, p):
        w, h = S[i]
        return {p + 32 * y + x for y in range(h) for x in range(w)}

    @lru_cache(None)
    def valid(i, p):
        return (
            0 <= p
            and p % 32 + S[i][0] <= 21
            and p // 32 + S[i][1] <= 21
            and not area(i, p) & (gap | walls)
        )

    def reach(i, blocked, src):
        q = deque([src])
        paths = {src: []}
        while q:
            p = q.popleft()
            for a, d in enumerate(D[1:], 1):
                t = p + d
                if t in paths or not valid(i, t) or area(i, t) & blocked:
                    continue
                q.append(t)
                paths[t] = paths[p] + [a]
        return paths

    @lru_cache(None)
    def distances(i, goal):
        q = deque([goal])
        dist = {goal: 0}
        while q:
            p = q.popleft()
            for d in D[1:]:
                t = p + d
                if valid(i, t) and dist.get(t, 100) > dist[p]:
                    q.appendleft(t)
                    dist[t] = dist[p]
                t = p + d * 5
                if (
                    valid(i, t)
                    and dist.get(t, 100) > dist[p] + 1
                    and not any(area(i, p + d * k) & walls for k in range(1, 5))
                ):
                    q.append(t)
                    dist[t] = dist[p] + 1
        return dist

    match = [list(p) for p in permutations(goals) if [u[1] for u in p] == S]
    if not match:
        return
    G = [
        v[0]
        for v in min(
            match, key=lambda p: sum(distances(i, p[i][0]).get(P[i], 99) for i in N)
        )
    ]

    def walk(i, steps):
        nonlocal active
        if active != i:
            yield click(P[i])
            active = i
        for a in steps:
            yield a
            P[i] += D[a]

    for _ in range(18):
        costs = [distances(i, G[i]) for i in N]
        if all(p == g for p, g in zip(P, G)):
            return
        travel = {}

        def paths(i):
            if i not in travel:
                travel[i] = reach(
                    i, set().union(*(area(j, P[j]) for j in N if j != i)), P[i]
                )
            return travel[i]

        best = None
        for i in N:
            priority = costs[i].get(P[i], 99)
            if not 0 < priority < 90:
                continue
            for p, steps in paths(i).items():
                for a, d in enumerate(D[1:], 1):
                    t = p + 5 * d
                    if costs[i].get(t, 90) >= priority:
                        continue
                    for j in N:
                        if j == i:
                            continue
                        blocked = set().union(
                            *(area(k, P[k]) for k in N if k != i and k != j)
                        )
                        if any(
                            area(i, p + d * k) & (blocked | walls) for k in range(1, 6)
                        ):
                            continue
                        w, h = S[i]
                        b, c = S[j]
                        for u in (
                            [p - b + 32 * y for y in range(1 - c, h)]
                            if d == 1
                            else [p + w + 32 * y for y in range(1 - c, h)]
                            if d == -1
                            else [p - 32 * c + x for x in range(1 - b, w)]
                            if d == 32
                            else [p + 32 * h + x for x in range(1 - b, w)]
                        ):
                            if not valid(j, u) or area(j, u) & blocked:
                                continue
                            paths2 = reach(j, blocked | area(i, p), P[j])
                            if u not in paths2:
                                continue
                            score = (
                                -100 * priority
                                + len(steps)
                                + len(paths2[u])
                                + (i != active)
                                + (P[j] == G[j]) * 3
                                + abs(t % 32 - G[i] % 32)
                                + abs(t // 32 - G[i] // 32)
                            )
                            item = score, i, j, a, t, steps, paths2[u]
                            if best is None or item < best:
                                best = item
        if best:
            _, i, j, a, t, u, v = best
            if u:
                yield from walk(i, u)
            yield from walk(j, v)
            g = yield a
            P[i] = t
            continue
        opts = [
            (len(paths(i)[G[i]]) + (active != i), i, paths(i)[G[i]])
            for i in N
            if P[i] != G[i] and G[i] in paths(i)
        ]
        if not opts:
            return
        _, i, path = min(opts)
        yield from walk(i, path)


def crate(g):
    objects = [t for t in parts(g, [11]) if t[5] >= 9]
    active = [t for t in parts(g, [14]) if t[5] >= 8]
    goals = [t for t in parts(g, [4]) if t[2] > 2]
    if len(active) != 1 or active[0][2:4] != (3, 3):
        return
    y, x = active[0][:2]
    oy, ox = y % 3, x % 3

    def co(y, x):
        return ((y - oy) // 3) * 32 + (x - ox) // 3

    def sample(y, x):
        return g[y + 1, x + 1]

    land = set()
    walls = set()
    for y0 in range(oy, 62, 3):
        for x0 in range(ox, 62, 3):
            q = co(y0, x0)
            if sample(y0, x0) != 2:
                land.add(q)
                if sample(y0, x0) == 15:
                    walls.add(q)
    box = []
    forms = []
    for j, i, h, w, c, n in objects:
        box.append(co(j, i))
        forms.append(
            tuple(
                b * 32 + a
                for b in range(h // 3)
                for a in range(w // 3)
                if sample(j + b * 3, i + a * 3) == 11
            )
        )
    desired = [co(j + 1, i + 1) for j, i, h, w, c, n in goals if h == w == 5]
    targets = sorted(co(j + 1, i + 1) for j, i, h, w, c, n in goals if h != 5 or w != 5)
    if len(desired) != 1 or len(targets) != len(box):
        return

    def reach(src, obst):
        q = deque([src])
        paths = {src: []}
        while q:
            p = q.popleft()
            for a in range(1, 5):
                t = p + D[a]
                if t in land and t not in obst and t not in walls and t not in paths:
                    paths[t] = paths[p] + [a]
                    q.append(t)
        return paths

    import heapq

    queue = [(0, 0, co(y, x), tuple(box), [])]
    best = {}
    while queue and len(best) < 10000:
        _, n, pos, B, seq = heapq.heappop(queue)
        if (pos, B) in best:
            continue
        best[pos, B] = n
        cells = [{p + d for d in form} for p, form in zip(B, forms)]
        occ = set.union(*cells)
        walk = reach(pos, occ)
        if sorted(B) == targets and desired[0] in walk:
            for z in seq + walk[desired[0]]:
                yield z
            return
        for i, area in enumerate(cells):
            for a, d in enumerate(D[1:], 1):
                push = [u - d for u in area if u - d in walk]
                if not push:
                    continue
                u = min(push, key=lambda v: len(walk[v]))
                for k in range(1, 6):
                    ns = {v + d * k for v in area}
                    if ns - land or ns & (occ - area):
                        break
                else:
                    k += 1
                if k < 2:
                    continue
                nxt = B[:i] + (B[i] + d * (k - 1),) + B[i + 1 :]
                if any(v + d * (k - 1) in walls for v in area):
                    continue
                steps = seq + walk[u] + [a]
                missing = sum(v not in targets for v in nxt)
                heapq.heappush(
                    queue, (len(steps) + 15 * missing, len(steps), u, nxt, steps)
                )


def mixed(g):
    actors = [t for t in parts(g, [14]) if t[5] >= 8]
    objs = [t for t in parts(g, [11]) if t[5] >= 9]
    outlines = [t for t in parts(g, [4]) if t[2] > 2]
    if not actors or any(h != 3 or w != 3 for y, x, h, w, c, n in actors):
        return
    oy, ox = actors[0][0] % 3, actors[0][1] % 3

    def co(y, x):
        return ((y - oy) // 3) * 32 + (x - ox) // 3

    def click(p):
        return 3 * (p % 32) + ox + 1, 3 * (p // 32) + oy + 1

    units = tuple(co(y, x) for y, x, *_ in actors)
    active = next(
        (i for i, p in enumerate(units) if g[click(p)[1], click(p)[0]] == 0), 0
    )
    B0 = tuple(co(y, x) for y, x, *_ in objs)
    shapes = [
        tuple(
            b * 32 + a
            for b in range(h // 3)
            for a in range(w // 3)
            if g[y + b * 3 + 1, x + a * 3 + 1] == 11
        )
        for y, x, h, w, c, n in objs
    ]
    finish = sorted(
        co(y + 1, x + 1) for y, x, h, w, c, n in outlines if w == 5 and h == 5
    )
    target = sorted(
        co(y + 1, x + 1) for y, x, h, w, c, n in outlines if w != 5 or h != 5
    )
    if len(finish) != len(units) or len(target) != len(B0):
        return
    land = set()
    pit = set()
    for y in range(oy, 62, 3):
        for x in range(ox, 62, 3):
            if 2 in g[y : y + 3, x : x + 3]:
                continue
            land.add(co(y, x))
            if g[y + 1, x + 1] == 15:
                pit.add(co(y, x))
    walkable = land - pit
    from functools import lru_cache

    @lru_cache(None)
    def bfs(p, blocked):
        todo = deque([p])
        paths = {p: []}
        while todo:
            z = todo.popleft()
            for a, d in enumerate(D[1:], 1):
                v = z + d
                if v in walkable and v not in blocked and v not in paths:
                    paths[v] = paths[z] + [a]
                    todo.append(v)
        return paths

    def slide(p, area, d, other):
        q = p
        for k in range(1, 18):
            nxt = {v + k * d for v in area}
            if nxt - land or nxt & other:
                break
            if not nxt & pit:
                q = p + k * d
                if k >= 5:
                    break
        return q

    import heapq

    seq = 0
    best = {}
    queue = [(0, 0, seq, units, active, B0, [])]
    while queue and len(best) < 3200:
        _, n, _, P, idx, B, path = heapq.heappop(queue)
        if (P, idx, B) in best:
            continue
        best[P, idx, B] = n
        if sorted(P) == finish and sorted(B) == target:
            for a in path:
                yield a
            return
        areas = [{z + v for v in shape} for z, shape in zip(B, shapes)]
        filled = set().union(*areas)

        def add(pos, actor, boxes, moves):
            nonlocal seq
            if (pos, actor, boxes) in best:
                return
            seq += 1
            h = sum(
                0
                if v in target
                else 20
                + min(abs(v // 32 - u // 32) + abs(v % 32 - u % 32) for u in target)
                for v in boxes
            )
            h += 4 * sum(v not in finish for v in pos)
            heapq.heappush(
                queue,
                (
                    n + len(moves) + h,
                    n + len(moves),
                    seq,
                    pos,
                    actor,
                    boxes,
                    path + moves,
                ),
            )

        for i, p in enumerate(P):
            blocks = set(P) - {p} | filled
            travel = bfs(p, frozenset(blocks))
            lead = [] if i == idx else [click(p)]
            for t in finish:
                if t != p and t in travel:
                    add(P[:i] + (t,) + P[i + 1 :], i, B, lead + travel[t])
            for j, b in enumerate(B):
                for a, d in enumerate(D[1:], 1):
                    st = [u - d for u in areas[j] if u - d in travel]
                    if not st:
                        continue
                    u = min(st, key=lambda v: len(travel[v]))
                    z = slide(b, areas[j], d, blocks - areas[j])
                    if z == b:
                        continue
                    add(
                        P[:i] + (u,) + P[i + 1 :],
                        i,
                        B[:j] + (z,) + B[j + 1 :],
                        lead + travel[u] + [a],
                    )
            for j, q in enumerate(P):
                if j == i:
                    continue
                for a, d in enumerate(D[1:], 1):
                    u = q - d
                    if u not in travel:
                        continue
                    z = slide(q, {q}, d, blocks - {q})
                    if z == q or z in travel:
                        continue
                    pos = list(P)
                    pos[i] = u
                    pos[j] = z
                    add(tuple(pos), i, B, lead + travel[u] + [a])


def hazard(g):
    goals = [(y + 2, x + 2) for y, x, h, w, c, n in parts(g, [4]) if h == w == 5]
    if len(goals) != 1:
        return
    target = goals[0]
    for _ in range(70):
        y, x = next(
            ((y + 1, x + 1) for y, x, h, w, c, n in parts(g, [14]) if h == w == 3),
            (-1, -1),
        )
        if y < 0:
            y, x = next(
                (
                    (int(r), int(c))
                    for r, c in np.argwhere(g[:-1] == 0)
                    if (r - target[0]) % 3 == (c - target[1]) % 3 == 0
                ),
                (-1, -1),
            )
            if y < 0:
                return
        q = deque([((y, x), [])])
        seen = set()
        while q:
            pos, path = q.popleft()
            if pos in seen:
                continue
            if pos == target:
                break
            seen.add(pos)
            for a, (dy, dx) in [(3, (0, -3)), (4, (0, 3)), (1, (-3, 0)), (2, (3, 0))]:
                i, j = pos[0] + dy, pos[1] + dx
                if 1 <= i < 62 and 1 <= j < 62 and g[i, j] not in (2, 15):
                    q.append(((i, j), path + [a]))
        else:
            return
        if not path:
            return
        g = yield path[0]


def pulse(g):
    # The two upper launchers fire down and the lower one fires up every six inputs.
    points = lambda c: [
        (y // 3 * 32 + x // 3, h, w) for y, x, h, w, k, n in parts(g, [c]) if y < 62
    ]
    p = points(14)[0][0]
    upper = sorted(v[0] for v in points(13))
    lower = upper.pop()
    target = next(v for v, h, w in points(4) if h == 5) + 33
    boxgoal = next(v for v, h, w in points(4) if h == 11) + 33
    box = points(11)[0][0]
    rock = {
        32 * j + i
        for j in range(21)
        for i in range(21)
        if 2 in g[3 * j : 3 * j + 3, 3 * i : 3 * i + 3]
    }
    pit = {
        32 * j + i
        for j in range(21)
        for i in range(21)
        if 15 in g[3 * j : 3 * j + 3, 3 * i : 3 * i + 3]
    }

    def area(p):
        return {p, p + 1, p + 32, p + 33}

    walls = rock.union(*(area(q) for q in upper))

    def cells(b):
        return {b + 1, b + 32, b + 33, b + 34, b + 65}

    def slide(tiles, d, blocked):
        n = 0
        for k in range(1, 6):
            dest = {p + k * d for p in tiles}
            if dest & blocked or any(
                p < 0 or p >= 21 * 32 or p % 32 >= 21 for p in dest
            ):
                break
            if not pit & dest:
                n = k
        return d * n

    start = p, box, lower, 0
    q = deque([start])
    parent = {start: None}
    while q and len(parent) < 90000:
        st = q.popleft()
        p, b, z, t = st
        if p == target and b == boxgoal:
            seq = []
            while parent[st]:
                pr, a = parent[st]
                seq.append((a, st))
                st = pr
            for a, (p, b, z, t) in seq[::-1]:
                g = yield a
            return
        for a, d in enumerate(D[1:], 1):
            u, v, w = p + d, b, z
            if u < 0 or u >= 32 * 21 or u % 32 >= 21 or u in walls | pit:
                continue
            if u in area(z):
                if abs(d) > 1:
                    continue
                w += slide(area(z), d, walls | cells(b))
                u = p
            if u in cells(b):
                if d not in (-1, -32) or b == boxgoal:
                    continue
                v += slide(cells(b), d, walls | area(z))
                u = p
            if t == 5:
                if u in (w - 64, w - 63):
                    continue
                if u in (w - 32, w - 31):
                    u += slide({u}, -32, walls | cells(v))
                elif any(u in (r + 64, r + 65) for r in upper):
                    u += slide({u}, 32, walls | area(w) | cells(v))
            nxt = u, v, w, (t + 1) % 6
            if nxt not in parent:
                parent[nxt] = st, a
                q.append(nxt)


def relay(g):
    # Send both shapes up, relay the launcher across the two pits,
    # then push the cross and the vertical player into their target rooms.
    def grid(frame, colour):
        return set(
            int(y) * 32 + int(x)
            for y, x in np.argwhere(
                (frame[:63, :63].reshape(21, 3, 21, 3) == colour).any(axis=(1, 3))
            )
        )

    def loc(i):
        green = grid(g, 14)
        return min(p for p in green if p + (32, 1)[i] in green)

    def footprint(p, i):
        return {p, p + (32, 1)[i]}

    def click(p):
        return p % 32 * 3 + 1, p // 32 * 3 + 1

    walls = grid(g, 2) | grid(g, 15)
    terrain = {32 * y + x for y in range(21) for x in range(21)} - walls
    upper, lower = sorted(y // 3 * 32 + x // 3 for y, x, h, w, c, n in parts(g, [13]))
    targets = {
        (h, w): (y + 1) // 3 * 32 + (x + 1) // 3
        for y, x, h, w, c, n in parts(g, [4])
        if h > 1
    }
    vgoal, hgoal = targets[8, 5], targets[5, 8]
    active = 0
    clock = 0

    def act(a):
        nonlocal clock, g
        g = yield a
        if isinstance(a, int):
            clock = (clock + 1) % 6

    def select(i):
        nonlocal active
        if i != active:
            yield from act(click(loc(i)))
            active = i

    def walk(goal, phase=None):
        # Plan in the free cells of this shape, tracking the pulse phase.
        # A point alone would fit in the narrow upper passage in either direction.
        start = loc(active), clock
        blocked = (
            grid(g, 11)
            | grid(g, 13)
            | grid(g, 12)
            | footprint(loc(1 - active), 1 - active)
        )
        permitted = terrain - blocked
        q = deque([(start, [])])
        seen = {start}
        while q:
            (p, t), seq = q.popleft()
            if p == goal and (phase is None or phase == t):
                for a in seq:
                    yield from act(a)
                return
            for a, d in enumerate(D[1:], 1):
                nxt = p + d, (t + 1) % 6
                if nxt not in seen and footprint(p + d, active) <= permitted:
                    seen.add(nxt)
                    q.append((nxt, seq + [a]))
        raise ValueError(("unreachable", goal, start))

    # Use the spark immediately below each piece at pulse time.
    for i in range(2):
        yield from select(i)
        yield from walk(lower - (2 - i) * 32, 0)
        if not i:
            # Thin piece waits in the one-cell-wide top entrance.
            mid = upper - 5
            yield from walk(mid + 1 + 64)
    yield from walk(upper + 2)
    yield from act(3)
    yield from select(0)
    yield from walk(mid + 2)
    yield from act(3)
    # Stage the return directly over the matching lower outline.
    yield from walk(hgoal + 1)
    yield from select(1)
    # Approach the left arm from above, avoiding its tip.
    left = min(grid(g, 11)) + 31
    yield from walk(left - 33)
    yield from act(2)
    yield from walk(hgoal - 32)
    yield from act(2)
    yield from walk(hgoal)
    yield from select(0)
    yield from walk(vgoal)
