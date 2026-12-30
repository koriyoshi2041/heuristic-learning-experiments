import numpy as np
from collections import deque


def read(g):
    y, x = next(
        (int(y), int(x))
        for y, x in np.argwhere(g == 12)
        if y < 59
        and x < 59
        and np.all(g[y : y + 2, x : x + 5] == 12)
        and np.all(g[y + 2 : y + 5, x : x + 5] == 9)
    )
    start = (y + 2, x + 2)
    tiles = {}
    targets = {}
    power = {}
    rot = set()
    unknown = {}
    for i in range(start[0] % 5, 60, 5):
        for j in range(start[1] % 5, 64, 5):
            if min(i, j) < 2 or j > 61:
                continue
            if (i, j) == start:
                tiles[i, j] = "S"
                continue
            a = g[i - 2 : i + 3, j - 2 : j + 3]
            if (
                np.sum(a == 5) > 10
                and np.isin(a[1:4, 1:4], range(6, 16)).any()
                and not (i >= 53 and j < 11)
            ):
                targets[i, j] = a[1:4, 1:4]
                tiles[i, j] = "G"
                continue
            if g[i, j] in (4, 5):
                continue
            if np.sum(a == 3) == 25:
                tiles[i, j] = "."
                continue
            if np.sum(a == 11) == 8:
                tiles[i, j] = "+"
                power[i, j] = 1 << len(power)
                continue
            if np.sum(a == 0) and np.sum(a == 8):
                tiles[i, j] = "c"
                continue
            if np.sum(a == 0) == 4:
                tiles[i, j] = "s"
                continue
            if np.sum(a == 0) > 0:
                tiles[i, j] = "r"
                rot.add((i, j))
                continue
            if np.sum(a == 3) > 6:
                unknown[i, j] = a
                tiles[i, j] = "?"
    key = g[55:61:2, 3:9:2].copy()
    return start, tiles, targets, key, power, rot, unknown


def route(g):
    start, tiles, targets, key, power, rot, unknown = read(g)
    colors = [12, 9, 14, 8]
    initcolor = colors.index(int(key[key != 5][0]))
    shapes = [
        np.array(list(v)).reshape(3, 3) == "1"
        for v in [
            "010110011",
            "111001101",
            "110011101",
            "010010111",
            "101101111",
            "011101010",
        ]
    ]
    shape, i0 = next(
        (a, i)
        for a, v in enumerate(shapes)
        for i in range(4)
        if np.array_equal(np.rot90(v, -i), key != 5)
    )
    states = [
        np.where(np.rot90(v, -i), c, 5)
        for c in colors
        for v in shapes
        for i in range(4)
    ]
    if not targets:
        from scout import scout

        yield from scout(g, read, states, solve)
        return
    cap = 21
    used_steps = 0

    def effects(frame):
        _, board, *_ = read(frame)
        return {p: v for p, v in board.items() if v in ("s", "r", "c")}

    eff = [effects(g)]
    if rot and "s" in tiles.values():
        # Probe the moving stations from a short reversible edge in the start room.
        d = next(
            (
                i
                for i, (dy, dx) in enumerate([(-5, 0), (5, 0), (0, -5), (0, 5)], 1)
                if tiles.get((start[0] + dy, start[1] + dx)) == "."
            ),
            None,
        )
        if d:
            for act in [d, d + 1 if d % 2 else d - 1] * 8:
                h = yield act
                used_steps += 1
                if used_steps == 1:
                    cap = 42 // (42 - int(np.sum(h[61] == 11)))
                e = effects(h)
                if e == eff[0] and used_steps % 2 == 0:
                    break
                eff.append(e)
    period = len(eff)
    jumps = {}
    for i, j in tiles:
        for di, dj in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            if not (0 <= i - di * 3 < 64 and 0 <= j - dj * 3 < 64):
                continue
            if g[i - di * 3, j - dj * 3] == 1:
                y, x = i, j
                while (y + 5 * di, x + 5 * dj) in tiles and (
                    y + 5 * di,
                    x + 5 * dj,
                ) not in targets:
                    y += 5 * di
                    x += 5 * dj
                jumps[i, j] = (y, x)
    path = solve(
        start,
        tiles,
        targets,
        power,
        states,
        initcolor * 24 + shape * 4 + i0,
        cap,
        used_steps,
        eff,
        jumps,
    )
    for a in path:
        yield a


def solve(start, tiles, targets, power, states, initstate, cap, used_steps, eff, jumps):
    valid = {
        p: {i for i, v in enumerate(states) if np.array_equal(t, v)}
        for p, t in targets.items()
    }
    adj = {}
    for pos in tiles:
        options = []
        for n, (dy, dx) in enumerate([(-5, 0), (5, 0), (0, -5), (0, 5)], 1):
            t = pos[0] + dy, pos[1] + dx
            if t in tiles:
                options.append((n, jumps.get(t, t)))
        adj[pos] = options
    trans = {
        c: [
            (v + (c == "r")) % 4
            + 4 * ((v // 4 + (c == "s")) % 6)
            + 24 * ((v // 24 + (c == "c")) % 4)
            for v in range(96)
        ]
        for c in ["r", "s", "c", None]
    }
    locks = {p: 1 << (k + len(power)) for k, p in enumerate(targets)}
    all_locks = sum(locks.values())
    queue = deque([(start, initstate, 0, cap - used_steps, b"")])
    seen = {}
    while queue and len(seen) < 400000:
        pos, state, used, energy, path = queue.popleft()
        phase = (len(path) + 1) % len(eff)
        if seen.get((pos, state, used, phase), -1) >= energy:
            continue
        seen[pos, state, used, phase] = energy
        if not energy:
            continue
        for n, t in adj[pos]:
            if t in targets and not used & locks[t]:
                if state not in valid[t]:
                    continue
                mask = used | locks[t]
                if mask & all_locks == all_locks:
                    return list(path) + [n]
                queue.append((t, state, mask, energy - 1, path + bytes([n])))
                continue
            nxt = trans[eff[phase].get(t)][state]
            b = power.get(t, 0)
            queue.append(
                (
                    t,
                    nxt,
                    used | b,
                    cap if b and not used & b else energy - 1,
                    path + bytes([n]),
                )
            )
    return []
