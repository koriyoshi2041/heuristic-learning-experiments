"""Small executable cache task. Decisions at time zero never see a future key."""

from random import Random
from collections import OrderedDict

C = 16
WIDTH = 128
# (feature index in tuple, probability of stable workload if 0 or 1)
REGIMES = {
    "same": (2, 0.15, 0.85),
    "weaker": (2, 0.30, 0.70),
    "reversed": (2, 0.85, 0.15),
    "null": (2, 0.50, 0.50),
    "moved": (3, 0.15, 0.85),
}
FEATURES = [tuple((k >> j) & 1 for j in range(4)) for k in range(16)]


def trace(seed, stable):
    """Four batches of scan + repeated working set. Seed shared across potential regimes."""
    rng = Random(seed)
    seq = []
    for b in range(4):
        n = rng.choice((11, 12, 13))
        start = 0 if stable else (b + 1) * 16
        keys = list(range(start, start + n))
        scan = list(range(100 + 32 * b, 100 + 32 * b + 32 - 2 * n))
        rng.shuffle(keys)
        seq.extend(scan)
        seq.extend(keys)
        rng.shuffle(keys)
        seq.extend(keys)
    assert len(seq) == WIDTH
    return seq


def run(seq, guarded):
    cache = OrderedDict.fromkeys(range(C - 1, -1, -1))
    # The same last-seen lookup is maintained on both arms.
    last = {key: -1 - key for key in range(C)}
    misses = 0
    for t, key in enumerate(seq):
        if key in cache:
            cache.move_to_end(key)
        else:
            misses += 1
            if t - last.get(key, -1000) <= 32 or not guarded:
                cache.popitem(last=False)
                cache[key] = None
        last[key] = t
    return misses


def cases(seed, n, stratified=True):
    rng = Random(seed)
    pool = []
    for i in range(n):
        if not pool:
            pool = list(range(16))
            rng.shuffle(pool)
        x = pool.pop() if stratified else rng.randrange(16)
        u = rng.random()
        t = rng.getrandbits(63)
        potential = []
        for stable in (False, True):
            seq = trace(t, stable)
            potential.append((run(seq, False), run(seq, True)))
        yield x, u, t, potential


def outcome(row, name):
    x, u, t, potential = row
    j, p0, p1 = REGIMES[name]
    stable = u < (p1 if FEATURES[x][j] else p0)
    return x, *potential[stable]
