import numpy as np
from vision import parts
from functools import lru_cache
from collections import deque


def route(g):
    if len([p for p in parts(g, [9]) if p[-1] == 12]) > 4:
        yield from finale(g)
        return
    if len([p for p in parts(g, [9]) if p[-1] == 12]) == 4:
        yield from panorama(g)
        return
    if 15 in g and len([p for p in parts(g, [9]) if p[-1] == 12]) >= 2:
        yield from travelblue(g)
        return
    if 8 in g[2:] and 15 in g and len([v for v in parts(g, [14]) if v[5] == 12]) == 1:
        yield from crossings(g)
        return
    if 8 in g[2:]:
        yield from convoy(g)
        return
    frogs = [
        (x + w // 2, y + h // 2, w)
        for y, x, h, w, c, n in parts(g, [14])
        if h == w and h >= 2
    ]
    if not frogs:
        return
    x, y, w = frogs[0]
    s = w + 2
    cells = {
        (i, j): int(g[j, i]) for i in range(x % s, 64, s) for j in range(y % s, 64, s)
    }
    board = {p for p, c in cells.items() if c in (1, 14)}
    positions = sorted(p for p, c in cells.items() if c == 12)
    if len(positions) > 1 or 15 in g:
        yield from travel(g)
        return
    D = [(0, -s), (0, s), (-s, 0), (s, 0)]

    def rail(p):
        opt = {p: []}
        q = deque([p])
        while q:
            u = q.popleft()
            for a, (dx, dy) in enumerate(D, 1):
                t = u[0] + dx, u[1] + dy
                if t not in opt and cells.get(t) in (5, 12):
                    opt[t] = opt[u] + [a]
                    q.append(t)
        return opt

    lines = [rail(p) for p in positions]
    ids = {p: i for i, path in enumerate(lines) for p in path}
    points = sorted(board | ids.keys())
    index = {p: i for i, p in enumerate(sorted(board))}
    bits = {p: 1 << (index[p] if p in board else len(board) + ids[p]) for p in points}
    jumps = []
    for p in points:
        for dx, dy in D:
            t = p[0] + dx, p[1] + dy
            u = t[0] + dx, t[1] + dy
            if t not in bits or u not in bits:
                continue
            trams = [(ids[q], q) for q in (p, t, u) if q not in board]
            if len(set(a for a, q in trams)) != len(trams):
                continue
            jumps.append((bits[p] | bits[t], bits[u], p, u, trams))

    @lru_cache(None)
    def path(p, q):
        return rail(p).get(q)

    @lru_cache(None)
    def dfs(s, loc):
        if s.bit_count() == 1:
            return []
        if dfs.cache_info().misses > 45000:
            return
        for m, b, x, y, trams in jumps:
            if s & m == m and s & b == 0:
                L = list(loc)
                steps = []
                for j, q in trams:
                    steps += path(loc[j], q)
                    L[j] = q
                rest = dfs(s ^ m ^ b, tuple(L))
                if rest is not None:
                    return steps + [x, y] + rest

    plan = dfs(sum(bits[p] for p, c in cells.items() if c == 14), tuple(positions))
    if plan:
        for a in plan:
            g = yield a


def read(g):
    frogs = [
        (x + w // 2, y + h // 2, w)
        for y, x, h, w, c, n in parts(g, [14])
        if h == w and h >= 2
    ]
    x, y, w = max(frogs, key=lambda t: t[2])
    s = w + 2
    cells = {
        (i, j): int(g[j, i])
        for i in range(x % s, 64, s)
        for j in range(y % s, 64, s)
        if j >= 1
    }
    board = {p for p, c in cells.items() if c in (1, 14, 15)}
    cars = set()
    for (i, j), c in cells.items():
        if c == 12 or (
            c in (14, 15)
            and 11
            in g[max(0, j - s // 2) : j + s // 2, max(0, i - s // 2) : i + s // 2]
        ):
            cars.add((i, j))
    D = [(0, -s), (0, s), (-s, 0), (s, 0)]

    def component(p, codes):
        opt = {p: []}
        q = deque([p])
        while q:
            u = q.popleft()
            for a, (dx, dy) in enumerate(D, 1):
                t = u[0] + dx, u[1] + dy
                if (
                    t not in opt
                    and cells.get(t) in codes
                    and (t not in cars or codes[0] == 5)
                ):
                    opt[t] = opt[u] + [a]
                    q.append(t)
        return opt

    rails = {p: component(p, (5, 12)) for p in cars}
    rooms = []
    board -= cars
    while board:
        loc = component(min(board), (1, 14, 15))
        rooms.append(set(loc))
        board -= loc.keys()
    return cells, rooms, rails, D


def local(g):
    cells, rooms, rails, D = read(g)
    cargo = [t for t in rails if cells[t] == 14]
    for room in rooms:
        pegs = {p for p in room if cells[p] == 14}
        permanent = {p for p in room if cells[p] == 15}
        edges = {}
        for p, r in rails.items():
            for t in r:
                if any((t[0] + dx, t[1] + dy) in room for dx, dy in D):
                    edges[t] = p
        incoming = set(cargo) & set(edges)
        if cargo and not incoming:
            continue
        active = pegs | incoming
        if len(active) < 2:
            continue
        exits = set(edges) - incoming
        # Prefer releasing the last peg on a carrier leading out of the room.
        for target in sorted(exits, key=lambda t: len(rails[edges[t]][t])) + [None]:
            if target is None and exits:
                continue
            if target and edges[target] in incoming:
                continue
            nodes = sorted(room | incoming | ({target} if target else set()))
            bits = {p: 1 << i for i, p in enumerate(nodes)}
            moves = []
            for p in nodes:
                if p in permanent or p == target:
                    continue
                for dx, dy in D:
                    m = p[0] + dx, p[1] + dy
                    t = m[0] + dx, m[1] + dy
                    if m not in bits or t not in bits or t in permanent:
                        continue
                    req = bits[p] | (0 if m in permanent else bits[m])
                    moves.append((req, bits[t], p, t))
            q = deque([(sum(bits[p] for p in active), [])])
            seen = set()
            while q and len(seen) < 20000:
                st, path = q.popleft()
                if st in seen:
                    continue
                seen.add(st)
                if st.bit_count() == 1 and (not target or st == bits[target]):
                    if target:
                        path = path[:-2] + rails[edges[target]][target] + path[-2:]
                    return path
                for req, new, p, t in moves:
                    if st & req == req and not st & new:
                        q.append((st ^ req ^ new, path + [p, t]))
    return []


def travel(g):
    if (g == 15).any() and any(g[j, i] == 15 for i, j in read(g)[2]):
        yield from ferries(g)
        return
    lastdir = None
    for _ in range(130):
        seq = local(g)
        if seq:
            for a in seq:
                g = yield a
            lastdir = None
            continue
        cells, rooms, rails, D = read(g)
        loaded = next((p for p in rails if cells[p] == 14), None)
        if loaded is None:
            return
        choices = []
        for a, (dx, dy) in enumerate(D, 1):
            t = loaded[0] + dx, loaded[1] + dy
            if cells.get(t) == 5 and (dx, dy) != lastdir:
                choices.append((a, dx, dy))
        if len(choices) != 1:
            path = joint(g)
            if not path:
                return
            for a in path:
                g = yield a
            lastdir = None
            continue
        a, dx, dy = choices[0]
        lastdir = (-dx, -dy)
        g = yield a


def joint(g):
    cells, rooms, rails, D = read(g)
    homes = tuple(rails)
    if not homes:
        return
    _UNUSED = 0
    static = set().union(*rooms)
    pegs = frozenset(p for p, c in cells.items() if c == 14)
    posts = {p for p, c in cells.items() if c == 15}
    work = deque([(pegs, homes, [])])
    seen = set()
    while work and len(seen) < 30000:
        S, P, seq = work.popleft()
        if (S, P) in seen:
            continue
        seen.add((S, P))
        if len(S) == 1:
            return seq
        for p in S:
            for dx, dy in D:
                m = p[0] + dx, p[1] + dy
                t = m[0] + dx, m[1] + dy
                if m in S | posts and t in (static | set(P)) - posts - S:
                    work.append(((S - {p, m}) | {t}, P, seq + [p, t]))
        for a, (dx, dy) in enumerate(D, 1):
            z = tuple(
                (x + dx, y + dy) if (x + dx, y + dy) in rails[k] else (x, y)
                for k, (x, y) in zip(homes, P)
            )
            if z != P:
                M = dict(zip(P, z))
                work.append((frozenset(M.get(p, p) for p in S), z, seq + [a]))


def ferries(g):
    # A purple bumper on a platform can be moved to serve several jumps.
    for _ in range(8):
        cells, rooms, rails, D = read(g)
        homes = tuple(sorted(rails))
        posts = {p for p, c in cells.items() if c == 15}
        frogs = frozenset(p for p, c in cells.items() if c == 14)
        fixed = set.union(*rooms) - posts
        cars = [j for j, p in enumerate(homes) if p not in posts]
        if len(frogs) == 1:
            return
        transit = len(frogs) == 2 and len(cars) == 1 and not frogs & rails.keys()
        exits = set()
        if transit:
            exits = {
                p
                for p in rails[homes[cars[0]]]
                if any((p[0] + dx, p[1] + dy) in frogs for dx, dy in D)
                and p[0] > max(x for x, y in frogs)
            }
        # Enumerate the joint state of both platforms and the remaining frogs.
        q = deque([(frogs, homes, [])])
        seen = set()
        steps = None
        while q and len(seen) < 70000:
            S, P, seq = q.popleft()
            if (S, P) in seen:
                continue
            seen.add((S, P))
            if len(S) == 1 and (not exits or S & exits):
                steps = seq
                break
            available = fixed | {P[j] for j in cars}
            bumps = (posts - set(homes)) | {
                P[j] for j in range(len(P)) if j not in cars
            }
            for p in S:
                for dx, dy in D:
                    m = p[0] + dx, p[1] + dy
                    t = m[0] + dx, m[1] + dy
                    if (m in S or m in bumps) and t in available and t not in S:
                        q.append(((S - {p, m}) | {t}, P, seq + [p, t]))
            for a, (dx, dy) in enumerate(D, 1):
                z = tuple(
                    (x + dx, y + dy) if (x + dx, y + dy) in rails[k] else (x, y)
                    for k, (x, y) in zip(homes, P)
                )
                if z != P and len(set(z)) == len(P):
                    M = dict(zip(P, z))
                    q.append((frozenset(M.get(p, p) for p in S), z, seq + [a]))
        if not steps:
            return
        for a in steps:
            g = yield a
        if not exits:
            return
        back = None
        for _ in range(30):
            cells, rooms, rails, D = read(g)
            p = next(p for p in rails if cells[p] == 14)
            direct = local(g)
            if direct:
                for a in direct:
                    g = yield a
                break
            moves = [
                (a, (-dx, -dy))
                for a, (dx, dy) in enumerate(D, 1)
                if (dx, dy) != back and cells.get((p[0] + dx, p[1] + dy)) == 5
            ]
            if not moves:
                return
            a, back = moves[0]
            g = yield a


def duo(g, mode="all", limit=90000):
    frogs = [
        (x + w // 2, y + h // 2, w)
        for y, x, h, w, c, n in parts(g, [14, 8])
        if h == w and h >= 2
    ]
    if not frogs:
        return
    x, y, w = max(frogs, key=lambda t: t[2])
    s = w + 2
    cells = {
        (i, j): int(g[j, i])
        for i in range(x % s, 64, s)
        for j in range(y % s, 64, s)
        if j >= 1
    }
    pad = {p for p, c in cells.items() if c in (1, 14, 8, 15, 12)}
    cars = sorted(
        p
        for p in pad
        if cells[p] == 12
        or (
            cells[p] in (14, 8)
            and 11
            in g[
                max(0, p[1] - s // 2) : p[1] + s // 2,
                max(0, p[0] - s // 2) : p[0] + s // 2,
            ]
        )
    )
    tracks = set(p for p, c in cells.items() if c == 5) | set(cars)
    posts = set(p for p in pad if cells[p] == 15)
    D = [(0, -s), (0, s), (-s, 0), (s, 0)]
    base = pad - set(cars)
    bits = {p: 1 << i for i, p in enumerate(sorted(base | tracks))}

    def bitsum(c):
        return sum(bits[p] for p in pad if cells[p] == c)

    def steps(path):
        ok = base | set(path)
        moves = []
        for i, j in sorted(ok - posts):
            for dx, dy in D:
                m = i + dx, j + dy
                t = i + dx * 2, j + dy * 2
                if m in ok and t in ok - posts:
                    moves.append((bits[i, j], bits[m], bits[t], (i, j), t))
        shifted = []
        if mode in ("all", "stage", "side"):
            for a, (dx, dy) in enumerate(D, 1):
                nxt = tuple(
                    (i + dx, j + dy) if (i + dx, j + dy) in tracks else (i, j)
                    for i, j in path
                )
                if nxt == path or len(set(nxt)) != len(nxt):
                    continue
                shifted.append(
                    (nxt, a, [(bits[u], bits[v]) for u, v in zip(path, nxt) if u != v])
                )
        return moves, shifted

    data = {}
    origin = bitsum(14), bitsum(8), tuple(cars)
    target = sum(bits[p] for p in cars)
    landing = sum(bits[p] for p in base if p[1] == max(z[1] for z in base))
    if mode == "stage":
        landing = sum(
            bits[p]
            for p in base
            if bits[p] & landing
            and any((p[0] + dx, p[1] - s) in posts for dx in (0, s))
            and p[0] > min(x for x, y in pad) + s
        )
    if mode == "side":
        landing = sum(bits[p] for p in base if p[0] == max(z[0] for z in base))
    q = deque([origin])
    parent = {origin: None}
    bump = bitsum(15)
    while q and len(parent) < limit:
        state = q.popleft()
        green, red, path = state
        if green.bit_count() == red.bit_count() == 1 and (
            mode == "all"
            or (mode in ("stage", "side") and (green | red) & landing == green | red)
            or (mode == "load" and green | red == target)
            or (mode == "right" and max(bits[p] for p in base) in (green, red))
        ):
            seq = []
            while parent[state]:
                state, t = parent[state]
                seq.extend(t[::-1])
            return seq[::-1]
        occ = green | red
        if path not in data:
            data[path] = steps(path)
        moves, shifted = data[path]
        for x, m, b, p, t in moves:
            if not x & occ or not m & (occ | bump) or b & occ:
                continue
            nxt = (
                ((green | b) & ~(x | m), red, path)
                if x & green
                else (green, (red | b) & ~(x | m), path)
            )
            if nxt not in parent:
                parent[nxt] = (state, [p, t])
                q.append(nxt)
        for z, a, changes in shifted:
            u, v = green, red
            for x, y in changes:
                if green & x:
                    u ^= x ^ y
                if red & x:
                    v ^= x ^ y
            nxt = u, v, z
            if nxt not in parent:
                parent[nxt] = (state, [a])
                q.append(nxt)


def convoy(g):
    # Two shuttle cars, one of each colour. Replan when the camera moves.
    def carseats():
        return sorted(
            (x + 2, y + 2, c)
            for y, x, h, w, c, n in parts(g, [8, 14, 12])
            if w == h == 4 and 11 in g[y - 1 : y + 5, x - 1 : x + 5]
        )

    if len(carseats()) != 2:
        return
    for _ in range(16):
        plan = duo(g, "load")
        if not plan:
            return
        for a in plan[:2]:
            g = yield a
        if all(c != 12 for x, y, c in carseats()):
            break
    for _ in range(24):
        x, y, c = carseats()[-1]
        if x + 6 >= 64 or g[y, x + 6] != 5:
            break
        g = yield 4
    # Move the left seat under its bumper, then align the right.
    for _ in range(12):
        x, y, c = carseats()[0]
        if g[y - 6, x] == 5:
            break
        g = yield 3
    for idx in [0, 1]:
        for _ in range(12):
            x, y, c = carseats()[idx]
            if g[y - 6, x] == 15:
                break
            g = yield (1 if g[y - 6, x] == 5 else 4)
    for _ in range(2):
        seats = carseats()
        x, y, c = next(q for q in seats if q[2] != 12)
        g = yield (x, y)
        g = yield (x, y - 12)
    # Jump in pairs along the bridge until the next island appears.
    for _ in range(8):
        frogs = sorted(
            (x + 2, y + 2) for y, x, h, w, c, n in parts(g, [8, 14]) if n == 12
        )
        if len(frogs) > 3:
            break
        x, y = frogs[0]
        g = yield x, y
        g = yield x + 12, y
    plan = duo(g)
    if plan:
        for a in plan:
            g = yield a


def shuttle(g, dest, paired=False):
    y, x, h, w, c, n = next(t for t in parts(g, [14, 8]) if t[5] == 12)
    ox, oy = (x + 2) % 6, (y + 2) % 6
    cells = {
        (i, j): int(g[j, i])
        for i in range(ox, 64, 6)
        for j in range(oy, 64, 6)
        if j >= 1
    }
    track = {p for p, c in cells.items() if c == 5}
    cars = sorted(
        (i, j)
        for (i, j), c in cells.items()
        if c in (14, 8, 15, 12)
        and 11 in g[max(0, j - 3) : j + 3, max(0, i - 3) : i + 3]
    )
    avail = track | set(cars)
    q = [dest]
    for x, y in q:
        for p in [(x + 6, y), (x - 6, y), (x, y + 6), (x, y - 6)]:
            if p in avail and p not in q:
                q.append(p)
    cars = [p for p in cars if p in q]
    origin = tuple(sorted(cars, key=lambda p: cells[p] == 15))
    todo = deque([(origin, [])])
    seen = set()
    while todo:
        S, seq = todo.popleft()
        if S in seen:
            continue
        seen.add(S)
        if S[0] == dest and (not paired or (dest[0], dest[1] + 6) in S):
            return seq
        for a, (dx, dy) in enumerate([(0, -6), (0, 6), (-6, 0), (6, 0)], 1):
            nxt = []
            for i, (x, y) in sorted(
                enumerate(S), key=lambda t: -dx * t[1][0] - dy * t[1][1]
            ):
                p = x + dx, y + dy
                nxt.append(
                    (
                        i,
                        p
                        if p in avail and all(p != other for j, other in nxt)
                        else (x, y),
                    )
                )
            z = tuple(p for j, p in sorted(nxt))
            z = (z[0],) + tuple(sorted(z[1:]))
            if z not in seen:
                todo.append((z, seq + [a]))


def crossings(g):
    def frogs():
        return sorted(
            (x + 2, y + 2, c) for y, x, h, w, c, n in parts(g, [8, 14]) if n == 12
        )

    seq = duo(g, "stage")
    if not seq:
        return
    for a in seq:
        g = yield a
    for _ in range(12):
        x, y, c = frogs()[0]
        if x + 12 >= 64 or g[y, x + 12] != 1:
            break
        g = yield x, y
        g = yield x + 12, y
    seq = duo(g, "side")
    if not seq:
        return
    # The first jump into the new room scrolls the view. Locate both
    # frogs again instead of following the stale final click pair.
    for a in seq[:-2]:
        g = yield a
    x0, y0, c = frogs()[0]
    x1, y1, c = frogs()[1]
    xr, yr, c = frogs()[-1]
    while g[y0, x0 + 6] == 15:
        g = yield x0, y0
        g = yield x0 + 12, y0
        x0 += 12
    while x1 < x0:
        g = yield x1, y1
        g = yield x1 + 12, y1
        x1 += 12
    # Put a carrier above the pair and take the lower frog across.
    for dest, post, jump in [
        ((x0, y0 - 12), False, [(x0, y0), (x0, y0 - 12)]),
        ((xr, yr - 18), True, [(xr, yr - 18), (xr, yr - 6)]),
        ((xr, yr - 12), False, [(xr, yr), (xr, yr - 12)]),
    ]:
        path = shuttle(g, dest, post)
        if path is None:
            return
        for a in path + jump:
            g = yield a


def blue(g, goal=lambda G, B: len(G) == 1, limit=120000):
    y, x, h, w, c, n = next(u for u in parts(g, [14]) if u[5] == 12)
    cells = {
        (i, j): int(g[j, i])
        for i in range((x + 2) % 6, g.shape[1], 6)
        for j in range((y + 2) % 6, 64, 6)
        if j >= 1
    }
    pad = {p for p, c in cells.items() if c in (1, 14, 9, 15, 12)}

    def color(c):
        return frozenset(p for p in pad if cells[p] == c)

    posts = color(15)
    jumps = {}
    for i, j in pad:
        jumps[i, j] = [
            ((i + dx, j + dy), (i + 2 * dx, j + 2 * dy))
            for dx, dy in [(0, 6), (0, -6), (6, 0), (-6, 0)]
            if (i + 2 * dx, j + 2 * dy) in pad - posts and (i + dx, j + dy) in pad
        ]
    origin = (color(14), color(9))
    parent = {origin: None}
    todo = deque([origin])
    while todo and len(parent) < limit:
        state = todo.popleft()
        G, B = state
        if goal(G, B):
            path = []
            while parent[state]:
                state, p, t = parent[state]
                path.extend((t, p))
            return path[::-1]
        occ = G | B
        for p in occ:
            for m, t in jumps[p]:
                if (m in occ or m in posts) and t not in occ:
                    z = ((G - {p, m}) | {t}, B) if p in G else (G, (B - {p}) | {t})
                    if z not in parent:
                        parent[z] = (state, p, t)
                        todo.append(z)


def travelblue(g):
    # The blue pair can leapfrog without capturing. Keep both to
    # provide a stepping stone at each end of the moving walkway.
    def frogs(c):
        return sorted(
            (x + 2, y + 2)
            for y, x, h, w, k, n in parts(g, [c])
            if w == h == 4 and n == 12
        )

    def car():
        return sorted(
            (x + 2, y + 2) for y, x, h, w, k, n in parts(g, [12]) if w == h == 4
        )

    x, y = min(frogs(14))
    j = next(
        b + 3 for b, a, h, w, k, n in parts(g, [15]) if a + 2 == x + 6 and b + 2 > y
    )
    for _ in range(12):
        i, t = car()[0]
        if (i, t) == (x, j):
            break
        g = yield (1 if g[t - 6, i] == 5 and t > j else 3 if t > j else 4)
    for a in blue(g, lambda G, B: (x, j) in G) or []:
        g = yield a
    g = yield 3
    for _ in range(12):
        x, y = frogs(14)[0]
        if g[y + 6, x] != 5:
            break
        g = yield 2
    for _ in range(12):
        x, y = frogs(14)[0]
        if g[y + 6, x] == 5:
            break
        g = yield 4
    g = yield 2
    x, y = frogs(14)[0]
    r = max(i for i, b in car() if b == y)
    for i, t, a in [(x, y, 3), (r, y + 12, 4)]:
        for _ in range(10):
            if g[t + 12, i] == 12 if a == 3 else g[t, i] == 14:
                break
            g = yield a
        for _ in range(10):
            u, v = sorted(frogs(9), key=lambda p: p[1])[-2:]
            if i in (u[0], v[0]):
                break
            k, b = max(u, v) if a == 3 else min(u, v)
            g = yield k, b
            g = yield (k + (-12 if a == 3 else 12), b)
        g = yield i, t
        g = yield i, t + (12 if a == 3 else -12)
    for _ in range(12):
        u, v = frogs(14)
        if abs(v[1] - u[1]) == 6 and u[0] == v[0]:
            break
        k, b = max((u, v), key=lambda p: p[1])
        g = yield 1 if g[b - 6, k] == 5 else 4
    u, v = frogs(14)
    g = yield v
    g = yield u[0], u[1] - 6


def panorama(g):
    x, y = next((x + 2, y + 2) for y, x, h, w, k, n in parts(g, [12]) if n == 16)
    for a in blue(g, lambda G, B: G == {(x, y)}) or []:
        g = yield a
    x, y = next(
        (x + 2, y + 2)
        for y, x, h, w, k, n in parts(g, [14])
        if n == 12 and 11 in g[y - 1 : y + 5, x - 1 : x + 5]
    )
    first = min(i + 2 for j, i, h, w, k, n in parts(g, [14]) if n == 12 and j + 2 != y)
    for i in range(24):
        if first - 6 * i <= 6:
            break
        g = yield 4
    left = g.copy()
    off = 0
    while g[y, x + 6] == 5 and off < 96:
        g = yield 4
        off += 6
    world = np.concatenate([left[:, :off], g], axis=1)
    world[y, x] = 5
    end = off
    path = blue(world)
    if not path:
        return
    for j in range(0, len(path), 2):
        a, b = path[j : j + 2]
        for _ in range(20):
            if min(a[0], b[0]) - off < 2:
                d = -1
            elif max(a[0], b[0]) - off > 61 or b[1] == y and off < end:
                d = 1
            else:
                break
            g = yield (4 if d > 0 else 3)
            off += 6 * d
        g = yield a[0] - off, a[1]
        g = yield b[0] - off, b[1]
        off = min(
            range(world.shape[1] - 63),
            key=lambda u: np.count_nonzero(world[2:, u : u + 64] != g[2:]),
        )


def rollout(g, limit=300000, ahead=2, stats=None, station=2):
    from heapq import heappush, heappop

    y, x, _, _, _, _ = min(q for q in parts(g, [14]) if q[-1] == 12)
    x += 2
    y += 2
    cells = {
        (i, j): int(g[j, i])
        for i in range(x % 6, 64, 6)
        for j in range(y % 6 + 6, 64, 6)
    }
    empty = tuple(sorted(p for p, c in cells.items() if c == 12))
    end = max((i, j) for (i, j), c in cells.items() if c == 9)
    train = tuple((end[0], end[1] + 6 * i) for i in range(5))
    track = {p for p, c in cells.items() if c == 5} | set(empty + train)
    goal = max(
        (i, j)
        for i, j in track
        if (i + 6, j) in cells and cells[i + 6, j] == 9 and j > y
    )
    mid = (x, y + 6)
    src = (x, y + 12)

    def distances(origin):
        d = {origin: 0}
        todo = deque(d)
        while todo:
            i, j = todo.popleft()
            for p in [(i - 6, j), (i + 6, j), (i, j - 6), (i, j + 6)]:
                if p in track and p not in d:
                    d[p] = d[i, j] + 1
                    todo.append(p)
        return d

    d = distances(goal)
    dm = distances(mid)
    ds = distances(src)

    def score(S):
        E, B, G = S
        if G:
            return d[G[0]] * 3 + abs(sum(d[p] < d[G[0]] for p in E + B) - ahead) * 6
        return 5 * (min(dm[p] for p in B) + min(ds[p] for p in E)) + d[src] * 3 + 16

    origin = empty, train, ()
    costs = {origin: 0}
    q = [(0, 0, origin)]
    parent = {origin: None}
    while q and len(costs) < limit:
        _, t, state = heappop(q)
        if t != costs[state]:
            continue
        E, B, G = state
        if (
            G
            and G[0] == (goal[0] - 6 * station, goal[1])
            and all((goal[0] - 6 * i, goal[1]) in E + B for i in range(station))
        ):
            seq = []
            while parent[state]:
                state, a = parent[state]
                seq += a[::-1]
            if stats is not None:
                stats.update(seen=len(costs), moves=len(seq))
            return seq[::-1]

        def push(z, acts):
            cost = t + len(acts)
            if costs.get(z, 100000) > cost:
                parent[z] = (state, acts)
                costs[z] = cost
                heappush(q, (cost + score(z), cost, z))

        if not G and src in E and mid in B:
            push((tuple(u for u in E if u != src), B, (src,)), [(x, y), src])
        if G:
            i, j = G[0]
            for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0)):
                w = (i + 2 * dx, j + 2 * dy)
                if (i + dx, j + dy) in B and w in E:
                    push((tuple(sorted(set(E) - {w} | set(G))), B, (w,)), [G[0], w])
        for a, (dx, dy) in enumerate(((0, -6), (0, 6), (-6, 0), (6, 0)), 1):
            nxt = {}
            for i, j in sorted(E + B + G, key=lambda p: -dx * p[0] - dy * p[1]):
                v = i + dx, j + dy
                nxt[i, j] = v if v in track and v not in nxt.values() else (i, j)
            push(tuple(tuple(sorted(nxt[p] for p in group)) for group in state), [a])

    if stats is not None:
        stats.update(seen=len(costs), moves=None)


def finale(g):
    # The first two cars are a bridge for the third. Let a blue
    # piece jump onto the bridge before the passenger crosses it.
    for a in rollout(g) or []:
        g = yield a
    mask = g.copy()
    y = min(y + 2 for y, x, h, w, k, n in parts(g, [14]) if n == 12)
    mask[: y - 6, :] = 10
    for a in blue(mask) or []:
        g = yield a
