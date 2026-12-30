import numpy as np
from vision import parts
from collections import deque


def route(g):
    button = next(
        ((x + 4, y + 4) for y, x, h, w, c, n in parts(g, [9]) if n == 69), None
    )
    if not button:
        return
    if button[1] != 58:
        for x in range(21, 42, 5):
            for y in (42, 45):
                if g[y, x] == 1:
                    g = yield x, y
        yield button
        return
    demos = {}
    for y, x, h, w, c, n in parts(g, list(range(6, 16))):
        if y < 54:
            continue
        if n == 6 and c == 11:
            dx, dy = (
                (0, -1)
                if y == 55
                else (0, 1)
                if y == 60
                else (-1, 0)
                if g[y + 1, x + 3] == 0
                else (1, 0)
            )
            demos[dx, dy] = (x, y)
        elif n == 1:
            demos["small"] = x, y
        elif n == 25:
            demos["big"] = x, y
        elif n == 13:
            demos["turn"] = x, y
        elif n == 9:
            demos[int(c)] = x, y
    keys = sorted(
        set(
            x + w // 2
            for y, x, h, w, c, n in parts(g, [1])
            if x >= 32 and y == 33 and n == 3
        )
    )
    world = [t for t in parts(g, list(range(6, 16))) if 3 <= t[0] < 32 and t[1] >= 32]
    player = next((t for t in world if t[5] in (14, 56)), None)
    goal = next(
        (t for t in world if t[5] in (16, 64) and t[4] != 6 and t[2] != t[3]), None
    )
    if not player or not goal:
        return
    y, x, h, w, c, n = player
    orient = next(
        i
        for i, (j, k) in enumerate(
            [
                (y, x + w // 2),
                (y + h // 2, x + w - 1),
                (y + h - 1, x + w // 2),
                (y + h // 2, x),
            ]
        )
        if g[j, k] != c
    )
    start = x, y, w // 4, orient, c
    y, x, h, w, c, n = goal
    size = int((n / 16) ** 0.5)
    if w > h:
        d = 0 if g[y, x + 2 * size] == c else 2
        end = x + size, y + size * (d == 0), size, d, c
    else:
        d = 3 if g[y + 2 * size, x] == c else 1
        end = x + size * (d == 3), y + size, size, d, c
    q = deque([(start, [])])
    waypoints = {
        (x, y)
        for y in range(4, 32, 4)
        for x in range(33, 61, 4)
        if (g[y : y + 4, x : x + 4] == c).sum() == 8
    }
    seen = set()
    while q:
        p, path = q.popleft()
        if p == end:
            break
        state = (p, len(path) % len(keys))
        if state in seen or len(path) > 30:
            continue
        seen.add(state)
        x, y, r, d, c = p
        for a in demos:
            u, v, t, o, b = x, y, r, d, c
            if isinstance(a, tuple):
                u += 4 * a[0]
                v += 4 * a[1]
            elif a == "small":
                t -= 1
            elif a == "big":
                t += 1
            elif a == "turn":
                o = (o + 1) % 4
            else:
                b = a
            if (
                1 <= t <= 3
                and 33 <= u <= 61 - t * 4
                and 4 <= v <= 32 - t * 4
                and 6 not in g[v : v + 4 * t, u : u + 4 * t]
            ):
                if (
                    (len(path) + 1) % len(keys)
                    and (u, v) in waypoints
                    or (len(path) + 1) % len(keys) == 0
                    and (u, v) not in waypoints
                    and (u, v, t, o, b) != end
                ):
                    continue
                if (g == 13).any() and v == 16 and len(path) % len(keys) >= 2:
                    continue
                q.append(((u, v, t, o, b), path + [a]))
    else:
        return
    lut = {}
    for a in dict.fromkeys(path):
        g = yield demos[a]
        bits = [i for i in range(2, 30) if g[36, i] in (1, 5)]
        lut[a] = max(
            ([y for y in range(33, 49, 3) if g[y, t] == 5] for t in bits), key=len
        )
    for i in range(0, len(path), len(keys)):
        for j, x in enumerate(keys):
            bits = lut[path[i + j]] if i + j < len(path) else []
            for y in range(33, 49, 3):
                if (g[y, x] == 5) != (y in bits):
                    g = yield (x, y)
        g = yield button
