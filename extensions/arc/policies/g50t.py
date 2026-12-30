import numpy as np
from collections import deque


def parse(g):
    candidates = [
        (int(y), int(x))
        for y, x in np.argwhere(g == 5)
        if 6 <= y < 62
        and 2 <= x < 62
        and (g[y - 2 : y + 3, x - 2 : x + 3] == 9).sum() == 24
    ]
    start = candidates[0]
    goal = next(
        (int(y), int(x))
        for y, x in np.argwhere(g == 9)
        if y > 5
        and y < 61
        and 1 <= x <= 62
        and (g[y - 1 : y + 2, x - 1 : x + 2] == 5).sum() == 8
    )
    d = 6
    board = set()
    buttons = {}
    doors = {}
    wires = {}
    for y, x in np.argwhere((g == 8) | (g == 11) | (g == 15)):
        p = int(y), int(x)
        if p in wires:
            continue
        c = len(wires) + 1
        wires[p] = c
        q = [p]
        for a, b in q:
            for u, v in [(a - 1, b), (a + 1, b), (a, b + 1), (a, b - 1)]:
                if (
                    0 <= u < 64
                    and 0 <= v < 64
                    and (u, v) not in wires
                    and g[u, v] == g[y, x]
                ):
                    q.append((u, v))
                    wires[u, v] = c
    for y in range(start[0] % d, 63, d):
        for x in range(start[1] % d, 64, d):
            if min(y, x) < 2 or max(y, x) > 61:
                continue
            t = g[y - 2 : y + 3, x - 2 : x + 3]
            if np.sum(t == 0) > 5:
                continue
            board.add((y, x))
            n = np.sum(t == 8)
            if n >= 18:
                doors[y, x] = wires[y, x]
            elif n >= 9:
                buttons[y, x] = wires[y, x]
            n = np.sum(t == 11)
            if n >= 18:
                doors[y, x] = -wires[y, x] - 1
            elif n >= 9:
                buttons[y, x] = -wires[y, x] - 1
    portals = {}
    pairs = {}
    for y, x in sorted(board):
        t = g[y - 2 : y + 3, x - 2 : x + 3]
        if (t[1:4, 1:4] == 15).all():
            buttons[y, x] = wires[y, x]
        elif np.sum(t == 15) >= 8:
            board.remove((y, x))
            continue
        if np.sum(g[y - 3 : y + 4, x - 3 : x + 4] == 15) >= 24 and g[y, x] == 5:
            pairs.setdefault(wires[y - 3, x], []).append((y, x))
    for c, ends in pairs.items():
        a, b = ends
        portals[a] = (b, c)
        portals[b] = (a, c)
    return board, start, goal, doors, buttons, d, portals


def route(g):
    board, start, goal, doors, buttons, d, portals = parse(g)
    runners = [
        (y, x)
        for y, x in sorted(board)
        if (g[y - 2 : y + 3, x - 2 : x + 3] == 14).sum() == 24
    ]
    directions = [(-d, 0), (d, 0), (0, -d), (0, d)]

    def roll(prev, pos, pressed, active):
        if not pos:
            return None, None
        nbr = [(pos[0] + i, pos[1] + j) for i, j in directions]
        avail = [
            w
            for w in nbr
            if w in board and (w not in doors or doors[w] in pressed | active)
        ]
        dest = next((w for w in avail if w != prev), prev)
        return pos, dest

    def paths(past):
        q = deque(
            [(start, [], [start], frozenset(), (None, runners[0] if runners else None))]
        )
        seen = set()
        while q:
            p, path, trace, latch, runner = q.popleft()
            tick = min(len(path), max([len(v) for v in past] + [0]))
            if (p, tick, latch, runner) in seen:
                continue
            seen.add((p, tick, latch, runner))
            if p == goal or p in buttons and buttons[p] >= -1:
                yield p, path, trace
            t = len(path)
            pressed = {buttons.get(v[min(t, len(v) - 1)]) for v in past}
            switches = pressed | {buttons.get(v[min(t + 1, len(v) - 1)]) for v in past}
            ghost = roll(*runner, switches, latch)
            for a, (di, dj) in enumerate([(-d, 0), (d, 0), (0, -d), (0, d)], 1):
                v = p[0] + di, p[1] + dj
                if (
                    v not in board
                    or v in doors
                    and doors[v] not in (latch if doors[v] < -1 else pressed)
                ):
                    continue
                if v in portals and portals[v][1] in switches | {buttons.get(ghost[1])}:
                    v = portals[v][0]
                was = pressed | {buttons.get(p), buttons.get(runner[1])}
                now = {buttons.get(u[min(t + 1, len(u) - 1)]) for u in past} | {
                    buttons.get(v),
                    buttons.get(ghost[1]),
                }
                active = latch.symmetric_difference(
                    c for c in now - was if c is not None and c < -1
                )
                q.append((v, path + [a], trace + [v], active, ghost))

    def plan(past):
        opts = list(paths(past))
        for p, path, tr in opts:
            if p == goal:
                return path
        if len(past) >= int(np.sum(g[:5] == 1)) // 9:
            return
        added = set()
        for p, path, tr in opts:
            if p in added:
                continue
            added.add(p)
            if not any(v[-1] == p for v in past):
                nxt = plan(past + [tr])
                if nxt:
                    return path + [5] + nxt

    return plan([]) or []
