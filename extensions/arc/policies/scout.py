from collections import deque
import numpy as np


# Optional write-only diagnostic output, cleared on entry to a fog level.
snapshot = None


def scout(g, read, states, solve):
    global snapshot
    snapshot = None
    memory = np.full_like(g, 5)
    events = []
    step = 0
    prev = None

    def observe(frame):
        nonlocal step, prev
        p = read(frame)[0]
        y, x = p
        if prev and prev != p:
            step += 1
        prev = p
        f = frame.copy()
        f[y - 2 : y + 3, x - 2 : x + 3] = 3
        mask = (memory == 5) & (f != 5)
        memory[mask] = f[mask]
        now = memory.copy()
        now[y - 2 : y + 3, x - 2 : x + 3] = frame[y - 2 : y + 3, x - 2 : x + 3]
        now[55:] = frame[55:]
        player, tiles, targets, key, batt, rot, _ = read(now)
        for i, j in list(tiles):
            t = (i, j)
            if not (2 <= i < 55 and 2 <= j < 62):
                continue
            if tiles[t] == "r":
                tiles[t] = "."
            if np.sum(frame[i - 2 : i + 3, j - 2 : j + 3] == 0) == 3:
                if int(np.sum(frame[i - 2 : i + 3, j - 2 : j + 3] == 1)) == 2:
                    events.append((step, t))
            if tiles[t] == "+" and (frame[i - 2 : i + 3, j - 2 : j + 3] == 3).all():
                tiles[t] = "."
                batt.pop(t, None)
                memory[i - 2 : i + 3, j - 2 : j + 3] = 3
        targets = {t: v for t, v in targets.items() if np.sum(v != 5) >= 5}
        jumps = {}
        for i, j in tiles:
            for di, dj in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                if not (0 <= i - di * 3 < 64 and 0 <= j - dj * 3 < 64):
                    continue
                if now[i - di * 3, j - dj * 3] == 1:
                    u, v = i, j
                    while (u + di * 5, v + dj * 5) in tiles and (
                        u + di * 5,
                        v + dj * 5,
                    ) not in targets:
                        u += di * 5
                        v += dj * 5
                    jumps[i, j] = (u, v)
        return player, tiles, targets, key, batt, jumps

    # Seek new rooms from the current boundary. A switch and the exit can
    # often be seen together before the approach to the last station.
    for _ in range(55):
        pos, tiles, targets, key, power, jumps = observe(g)
        state = next(i for i, v in enumerate(states) if np.array_equal(v, key))
        energy = int(np.sum(g[61] == 11)) // 2
        src = set(t for t, v in tiles.items() if v in ("s", "c"))
        fx = {p: tiles[p] for p in src}
        if len(events) >= 3 and len(set(p for i, p in events)) >= 3 and targets:
            # Fit an oscillating station to observed positions along a corridor.
            for axis in [0, 1]:
                anchor = events[-1][1]
                if len({p[axis] for i, p in events}) < 3:
                    continue
                vertical = [p for p in tiles if p[1 - axis] == anchor[1 - axis]]
                seq = sorted(vertical)
                candidates = []
                for a in range(len(seq)):
                    for b in range(a + 3, len(seq) + 1):
                        vals = seq[a:b] + seq[a + 1 : b - 1][::-1]
                        n = len(vals)
                        for k in range(n):
                            if all(vals[(i + k) % n] == p for i, p in events):
                                candidates.append(
                                    [
                                        fx | {vals[(step + k + j) % n]: "r"}
                                        for j in range(n)
                                    ]
                                )
                if len(candidates) == 1:
                    plan = solve(
                        pos,
                        tiles,
                        targets,
                        power,
                        states,
                        state,
                        21,
                        21 - energy,
                        candidates[0],
                        jumps,
                    )
                    if plan:
                        view = memory.copy()
                        view[55:] = g[55:]
                        # Draw static cells as remembered. Erase old cross sightings
                        # and overlay the currently visible region.
                        for _, (r, c) in events:
                            view[r - 2 : r + 3, c - 2 : c + 3] = 3
                        view[g != 5] = g[g != 5]
                        snapshot = dict(
                            step=step,
                            grid=view,
                            sightings=list(events),
                            period=len(candidates[0]),
                            remaining=len(plan),
                        )
                        for act in plan:
                            yield act
                        return
        # During exploration evaluate all short paths with currently known effects.
        q = deque([(pos, state, energy, 0, [])])
        seen = set()
        best = -1e9
        choice = []
        dest = next(iter(targets.values()), None)
        if dest is not None:
            correct = {
                i // 4
                for i, v in enumerate(states)
                if any(np.array_equal(np.rot90(v, r), dest) for r in range(4))
            }
        for_search = bool(targets) and len(src) >= 2
        while q:
            p, s, fuel, spent, path = q.popleft()
            tag = (p, s, spent)
            if tag in seen:
                continue
            seen.add(tag)
            y, x = p
            if path:
                if not for_search:
                    score = (90 if p in src else 0) + y - len(path) * 2
                else:
                    score = (
                        (300 if s // 4 in correct else 0)
                        + x
                        - len(path) * 1.2
                        + min(8, fuel) * 1.3
                    )
                    if events:
                        score += (
                            -abs(x - events[-1][1][1]) - abs(y - events[-1][1][0])
                        ) * 0.6
                if score > best:
                    best = score
                    choice = path
            if len(path) >= 18 or fuel <= 1:
                continue
            for a, (dy, dx) in enumerate([(-5, 0), (5, 0), (0, -5), (0, 5)], 1):
                t = y + dy, x + dx
                if t not in tiles or t in targets:
                    continue
                t = jumps.get(t, t)
                c = fx.get(t)
                st = (
                    s % 4
                    + 4 * ((s // 4 + (c == "s")) % 6)
                    + 24 * ((s // 24 + (c == "c")) % 4)
                )
                b = power.get(t, 0)
                q.append(
                    (
                        t,
                        st,
                        21 if b and not spent & b else fuel - 1,
                        spent | b,
                        path + [a],
                    )
                )
        if not choice:
            return
        g = yield choice[0]
