import numpy as np
from vision import parts
from collections import deque


def divider(g):
    return next(
        x for x in range(8, 63) if (g[:, x] == 0).sum() > 9 and (g[:, x] == 5).sum() > 9
    )


def controls(g):
    return sorted(
        (k, (x + w // 2, y + h // 2))
        for y, x, h, w, k, n in parts(g, [1, 2] + list(range(6, 16)))
        if x > divider(g) and n > 4
    )


def road(g):
    x = divider(g)
    field = ~np.isin(g[:, :x], [0, 3, 4, 5])
    return {
        (2 * int(i), 2 * int(j))
        for j, i in zip(*np.where(field.reshape(32, 2, x // 2, 2).all(axis=(1, 3))))
    }


def locate(g, k):
    y, x = np.argwhere(g[:, : divider(g)] == k)[0]
    return int(x), int(y)


def search(p, t, base, states, keys, portals):
    init = (p, (0,) * len(keys))
    q = deque([init])
    parent = {init: None}
    cache = {}
    while q and len(parent) < 200000:
        v = q.popleft()
        u, S = v
        if u == t:
            seq = []
            while parent[v]:
                v, a = parent[v]
                seq.append(a)
            return seq[::-1]
        if S not in cache:
            cache[S] = base.union(*(z[s] for z, s in zip(states, S)))
        A = cache[S]

        def add(w, a):
            if w not in parent:
                parent[w] = v, a
                q.append(w)

        for a, (dx, dy) in enumerate([(0, -2), (0, 2), (-2, 0), (2, 0)], 1):
            w = (u[0] + dx, u[1] + dy)
            if w in A:
                add((w, S), a)
        if u in portals:
            w, button = portals[u]
            add((w, S), button)
        for i, z in enumerate(states):
            opts = (
                keys[i][S[i]]
                if isinstance(keys[i], list)
                else [((S[i] + 1) % len(z), keys[i])]
            )
            for h, a in opts:
                if u not in z[S[i]] - z[h]:
                    add((u, S[:i] + (h,) + S[i + 1 :]), a)


def switches(g):
    return [
        (int(x), int(y))
        for y, x, h, w, k, n in parts(g[:, : divider(g)], range(6, 16))
        if h == 2 and w == 4 and n == 6
    ]


def claw(g):
    ctrl = controls(g)
    if sum(c == 10 for c, k in ctrl) < 2:
        return {}, None
    row = next(k[1] for c, k in ctrl if c == 10)
    keys = sorted(k for c, k in ctrl if k[1] == row)
    close = next(k for c, k in ctrl if c == 8)
    y, x, h, w, c, n = max(
        (r for r in parts(g[:, : divider(g)], [8])), key=lambda r: r[-1]
    )
    src = x + 3, y + 4
    rails = lambda x, y: (
        g[y, x] == 0 or x == src[0] and g[y, x] == 8
    ) and x + 5 < divider(g)
    xy = [src]
    links = {}
    for u in xy:
        links[u] = {}
        for (dx, dy), a in zip([(-4, 0), (0, -4), (4, 0), (0, 4)], keys):
            v = u[0] + dx, u[1] + dy
            if rails(*v):
                links[u][v] = a
                if v not in xy:
                    xy.append(v)
    y, x, h, w, c, n = max(
        (r for r in parts(g[:, : divider(g)], [12])), key=lambda r: r[-1]
    )
    dock = x + w - 9, y + h // 2
    if dock not in xy:
        return set(keys + [close]), None
    path = {src: []}
    for u in (todo := [src]):
        for v, a in links[u].items():
            if v not in path:
                todo.append(v)
                path[v] = path[u] + [a]
    return set(keys + [close]), (
        links,
        dock,
        path[dock] + ([close] if src != dock else []),
        w - 2,
        h,
    )


def carriage(info):
    links, dock, seq, w, h = info
    xy = [dock] + [p for p in links if p != dock]
    shift = [[(xy.index(v), a) for v, a in links[u].items()] for u in xy]
    return [
        {
            (x + 9 - w + i, y - h // 2 + j)
            for i in range(0, w, 2)
            for j in range(0, h, 2)
        }
        for x, y in xy
    ], shift


def route(g):
    if any(
        h == w == 8 and n == 28 for y, x, h, w, k, n in parts(g[:, : divider(g)], [8])
    ):
        yield from console(g)
        return
    for _ in range(8):
        p = locate(g, 14)
        t = locate(g, 11)
        skip, info = claw(g)
        if info:
            for k in info[2]:
                g = yield k
        start = road(g)
        base = start.copy()
        keys = []
        states = []
        for c, k in controls(g):
            if k in skip:
                continue
            g = yield k
            curr = road(g)
            if curr == start:
                continue
            cycle = [start]
            for _ in range(16):
                cycle.append(curr)
                g = yield k
                curr = road(g)
                if curr == start:
                    break
            common = start.intersection(*cycle)
            base &= common
            states.append([f - common for f in cycle])
            keys.append(k)
        portals = {}
        for c, k in controls(g):
            if k in skip or k in keys:
                continue
            pair = sorted(
                (x, y)
                for x, y in start
                if c in g[y : y + 2, x : x + 2]
                and len(np.unique(g[y : y + 2, x : x + 2])) == 2
            )
            if len(pair) == 2:
                a, b = pair
                portals[a] = (b, k)
                portals[b] = (a, k)
        if info:
            obj, moves = carriage(info)
            keys.append(moves)
            states.append(obj)
            base = {
                u
                for u in base
                if not set(g[u[1] : u[1] + 2, u[0] : u[0] + 2].ravel()) & {8, 12}
            }
        seq = search(p, t, base, states, keys, portals)
        if not seq:
            choices = [
                search(p, (x, y - y % 2), base, states, keys, portals)
                for x, y in switches(g)
            ]
            seq = min((z for z in choices if z), key=len, default=[])
        if not seq:
            return
        for a in seq:
            g = yield a


def tiles(g, c):
    return [
        (x, y)
        for y in range(0, 64, 2)
        for x in range(0, 64, 2)
        if np.all(g[y : y + 2, x : x + 2] == c)
    ]


def specks(g, colors):
    return [
        (x, y)
        for y in range(0, 62, 2)
        for x in range(0, divider(g), 2)
        if set(g[y : y + 2, x : x + 2].ravel()) == set(colors)
    ]


def path(g, t):
    board = ~np.isin(g, [3, 4, 5])
    board[:, : divider(g)] &= g[:, : divider(g)] != 0
    cells = {
        (int(x) * 2, int(y) * 2)
        for y, x in np.argwhere(board.reshape(32, 2, 32, 2).all((1, 3)))
    }
    return search(tiles(g, 14)[0], t, cells, [], [], {})


def walk(g, t):
    for a in path(g, t):
        g = yield a
    return g


def sliders(g, t, key):
    start = road(g)
    cycle = [start]
    for _ in range(10):
        g = yield key
        layer = road(g)
        if layer == start:
            break
        cycle.append(layer)
    for a in search(tiles(g, 14)[0], t, set(), [cycle], [key], {}):
        g = yield a
    return g


def transport(g, hub, tele, change, close):
    def select(g, colors):
        g = yield 2
        for _ in range(4):
            if hub in specks(g, colors):
                break
            g = yield change
        g = yield 1
        g = yield tele
        return g

    # Open the blue portal to reach the pressure pads of the overhead crane.
    g = yield from select(g, [9, 10])
    left = g[:, : divider(g)]
    y, x, h, w, k, n = max(parts(left, [8]), key=lambda z: z[-1])
    src = x + w // 2, y + h // 2
    y, x, h, w, k, n = next(z for z in parts(left, [8]) if z[2:4] == (4, 4))
    pickup = x + 2, y + 2
    # Follow the white rail from the crosspiece up to its highest endpoint.
    dx = [(0, -4), (0, 4), (-4, 0), (4, 0)]
    graph = {pickup: []}
    for p in (queue := [pickup]):
        for i, (a, b) in enumerate(dx):
            x, y = p[0] + a, p[1] + b
            if (
                0 <= x < left.shape[1]
                and 0 <= y < left.shape[0]
                and (x, y) not in graph
                and (
                    left[y, x] == 0
                    or (y == pickup[1] and x <= src[0] and x >= pickup[0])
                )
            ):
                graph[x, y] = graph[p] + [i]
                queue.append((x, y))

    def drive(g, plan):
        from itertools import groupby

        for i, run in groupby(plan):
            g = yield i + 1
            k = dict(controls(g))[[15, 10, 12, 14][i]]
            for _ in run:
                g = yield k
            g = yield (i ^ 1) + 1
        return g

    g = yield from drive(g, [i ^ 1 for i in reversed(graph[src])])
    g = yield close
    g = yield from drive(g, graph[min(graph, key=lambda q: q[1])])
    g = yield tele
    g = yield from select(g, [11, 12])
    goal = next(p for p in tiles(g, 11) if p[0] > divider(g) and g[p[1] - 1, p[0]] == 2)
    return (yield from walk(g, goal))


def console(g):
    buttons = dict(controls(g))
    tele, shift = buttons[6], buttons[11]
    hub = min(specks(g, [6, 7]), key=lambda p: p[0])
    s = switches(g)[0]
    rainbow = next(
        (x - x % 2, y - y % 2)
        for y in range(62)
        for x in range(divider(g) - 1)
        if set(g[y : y + 2, x : x + 2].ravel()) == {7, 8, 10, 11}
    )
    g = yield from walk(g, hub)
    g = yield tele
    back = tiles(g, 14)[0]
    g = yield from walk(g, s)
    close = dict(controls(g))[8]
    g = yield from walk(g, back)
    g = yield tele
    # Leave the hub before rotating the bridge to avoid teleporting back.
    g = yield from walk(g, (hub[0], hub[1] + 2))
    g = yield tele
    g = yield from sliders(g, rainbow, shift)
    change = next(
        (x, y)
        for y in range(62)
        for x in range(divider(g), 62)
        if set(g[y : y + 2, x : x + 2].ravel()) == {7, 8, 10, 11}
    )
    g = yield from sliders(g, hub, shift)
    yield from transport(g, hub, tele, change, close)
