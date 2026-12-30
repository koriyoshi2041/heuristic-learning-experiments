"""Read clue tiles as constraints and read pink marks as switch effects."""

import numpy as np


def binary(effects, goals):
    # Each bit is a constrained tile. A move flips several bits at once.
    # Reduce switch masks to a basis and enumerate only the free choices.
    basis, free = {}, []
    for i, effect in enumerate(effects.values()):
        mask = sum(1 << k for k, p in enumerate(goals) if p in effect)
        if not mask:
            continue
        clicks = 1 << i
        while mask:
            k = mask.bit_length() - 1
            if k not in basis:
                basis[k] = mask, clicks
                break
            m, a = basis[k]
            mask ^= m
            clicks ^= a
        if not mask:
            free.append(clicks)
    mask = sum(1 << i for i, p in enumerate(goals) if goals[p])
    paths = [0]
    while mask:
        m, a = basis[mask.bit_length() - 1]
        mask ^= m
        paths[0] ^= a
    for x in free:
        paths += [a ^ x for a in paths]
    best = min(paths, key=int.bit_count)
    return [p for i, p in enumerate(effects) if best >> i & 1]


def route(g):
    colors = list(
        dict.fromkeys(int(v) for v in g[:12, 52:].ravel() if v > 5 and v != 6)
    )
    if not np.any(g[:6, 52:] == 4):
        colors = [9, 8]
    targets = {}
    # Active clue tiles sit on grey. Ignore the solved examples on black.
    for y in range(59):
        for x in range(59):
            if (
                g[y, x] not in (0, 2, 3)
                or (y and g[y - 1, x] != 4)
                or (x and g[y, x - 1] != 4)
            ):
                continue
            t = g[y : y + 6 : 2, x : x + 6 : 2]
            if t[1, 1] <= 5 or np.isin(t, [0, 2, 3]).sum() != 8:
                continue
            for r, c in np.argwhere((t == 0) | (t == 2)):
                u, v = map(int, (y + 2 + 8 * (r - 1), x + 2 + 8 * (c - 1)))
                ok = targets.setdefault((v, u), set(colors))
                if t[r, c] == 0:
                    ok.intersection_update([t[1, 1]])
                else:
                    ok.discard(t[1, 1])
    if len(colors) > 2:
        moves = []
        for (x, y), ok in targets.items():
            n = min((colors.index(v) - colors.index(g[y, x])) % len(colors) for v in ok)
            moves.extend([(x, y)] * n)
        return moves
    # A switch outside the clue set may be cheaper than touching two cells.
    effects = {p: {p} for p in targets}
    for i, j in np.argwhere(g == 6):
        if g[i - 1, j] == g[i, j - 3] == 4:
            x, y = int(j), int(i + 2)
            effects[x, y] = {(x, y)}
            for u, v in np.argwhere(g[y - 2 : y + 4 : 2, x - 2 : x + 4 : 2] == 6):
                effects[x, y].add((x + 8 * (v - 1), y + 8 * (u - 1)))
    return binary(
        effects, {(x, y): g[y, x] not in ok for (x, y), ok in targets.items()}
    )
