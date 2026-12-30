import numpy as np
from vision import parts
from collections import deque
import heapq

dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]


def route(g):
    pos = sorted((x + h // 2, y + h // 2) for y, x, h, w, k, n in parts(g, [10]))
    if len(pos) != 2:
        return
    s = next(iter(parts(g, [10])))[2]
    if (g == 14).any():
        yield from switches(g, pos, s)
        return
    empty = set()
    danger = set()
    blocks = set()
    for x in range(pos[0][0] % s, 64, s):
        for y in range(pos[0][1] % s, 64, s):
            if not (0 < x < 63 and 1 < y < 62):
                continue
            colors = frozenset(map(int, g[y - 1 : y + 1, x - 1 : x + 1].ravel()))
            if colors == {8, 5}:
                danger.add((x, y))
            elif g[y, x] in [5, 10, 9]:
                empty.add((x, y))
                if g[y, x] == 9:
                    blocks.add((x, y))

    def move(p, a):
        x, y = p
        dx, dy = dirs[a - 1]
        return x + dx * s, y + dy * s

    def step(p, a, B):
        q = move(p, a)
        return None if q in danger else q if q in empty and q not in B else p

    def plan(B):
        q = [(0, tuple(pos), [], set(pos))]
        seen = set()
        while q:
            d, (u, v), path, cells = heapq.heappop(q)
            if (u, v) in seen:
                continue
            seen.add((u, v))
            if u == v:
                return path, cells
            for a in range(1, 5):
                pair = step(u, a, B), step(v, [1, 2, 4, 3][a - 1], B)
                if None not in pair and pair not in seen:
                    heapq.heappush(q, (d + 1, pair, path + [a], cells.union(pair)))
        return [], set()

    if len(blocks) == 1:
        z = next(iter(blocks))
        queue = deque([(z, [])])
        checked = set()
        options = []
        while queue:
            p, seq = queue.popleft()
            if p in checked:
                continue
            checked.add(p)
            path, _ = plan({p})
            if path:
                options.append(([z] + seq + [pos[0]] if seq else []) + path)
            for a in range(1, 5):
                v = move(p, a)
                if v in empty and v not in pos:
                    queue.append((v, seq + [a]))
        if options:
            for a in min(options, key=len):
                yield a
            return
    path, cells = plan(set())
    moved = False
    for _ in range(12):
        overlap = cells & blocks
        if not overlap:
            break
        q = deque((p, p, []) for p in sorted(overlap))
        seen = set()
        while q:
            orig, p, seq = q.popleft()
            if p in seen:
                continue
            seen.add(p)
            if p not in cells:
                yield orig
                for a in seq:
                    yield a
                blocks.remove(orig)
                blocks.add(p)
                moved = True
                break
            for a in range(1, 5):
                v = move(p, a)
                if v in empty and v not in blocks and v not in pos:
                    q.append((orig, v, seq + [a]))
        else:
            return
    if moved:
        yield pos[0]
    for a in path:
        yield a


def switches(g, pos, s):
    sw = {}
    door = {}
    for y, x, h, w, c, n in parts(g, [12, 14, 15]):
        for a in range(x + s // 2, x + w, s):
            for b in range(y + s // 2, y + h, s):
                if h == w == s:
                    sw[a, b] = c
                else:
                    door[a, b] = c
    if (g == 9).any():
        yield from coupled(g, pos, s, sw, door)
        return

    def move(p, a, on):
        dx, dy = dirs[a - 1]
        x, y = p[0] + s * dx, p[1] + s * dy
        v = x, y
        if (
            0 < x < 63
            and 1 < y < 62
            and (g[y, x] in (5, 10) or v in sw or door.get(v, 0) in on)
        ):
            return v
        return p

    queue = deque([(tuple(pos), [])])
    seen = set()
    while queue:
        (l, r), path = queue.popleft()
        if l == r:
            for a in path:
                yield a
            return
        on = sw.get(l), sw.get(r)
        for a in range(1, 5):
            v = move(l, [1, 2, 4, 3][a - 1], on), move(r, a, on)
            if v not in seen and all(
                p not in door or door[p] in (sw.get(v[0]), sw.get(v[1])) for p in v
            ):
                seen.add(v)
                queue.append((v, path + [a]))


def coupled(g, pos, s, sw, door):
    start = next((x + w // 2, y + h // 2) for y, x, h, w, c, n in parts(g, [9]))
    cells = set(sw) | set(door) | set(pos) | {start}
    danger = set()
    for x in range(start[0] % s, 64, s):
        for y in range(start[1] % s, 64, s):
            if min(x, y) < 2 or max(x, y) > 61:
                continue
            colors = set(map(int, g[y - 1 : y + 1, x - 1 : x + 1].ravel()))
            if colors == {8, 5}:
                danger.add((x, y))
            elif colors == {5}:
                cells.add((x, y))
    nxt = {}
    for p in cells:
        x, y = p
        nxt[p] = [
            None if u in danger else u if u in cells else p
            for dx, dy in dirs
            for u in [(x + s * dx, y + s * dy)]
        ]
    state = (*pos, start, False)
    prev = {state: None}
    queue = deque([state])
    while queue:
        u = queue.popleft()
        l, r, b, mode = u
        if l == r:
            path = []
            while prev[u] is not None:
                u, a = prev[u]
                path.append(a)
            for a in path[::-1]:
                yield a
            return
        on = sw.get(l), sw.get(r)
        opts = [((l, r, b, not mode), l if mode else b)]
        if mode:
            for a, v in enumerate(nxt[b], 1):
                if (
                    v
                    and v not in sw
                    and v not in (l, r, b)
                    and (v not in door or door[v] in on)
                ):
                    opts.append(((l, r, v, True), a))
        else:
            for a, (x, y) in enumerate(
                zip(nxt[l], [nxt[r][i] for i in (0, 1, 3, 2)]), 1
            ):
                if x is None or y is None:
                    continue
                if x == b or x in door and door[x] not in on:
                    x = l
                if y == b or y in door and door[y] not in on:
                    y = r
                on2 = sw.get(x), sw.get(y)
                if any(z in door and door[z] not in on2 for z in (x, y, b)):
                    continue
                opts.append(((x, y, b, False), a))
        for v, a in opts:
            if v not in prev:
                prev[v] = (u, a)
                queue.append(v)
