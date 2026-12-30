"""Any columns, no simulator, task relation or privileged feature names."""

from itertools import product
from fractions import Fraction
from collections import Counter
from functools import lru_cache


def signs(grouped_costs):
    return tuple(tuple(1 if a > b else -1 for a, b in row) for row in grouped_costs)


def pairs(grouped_costs):
    rows = signs(grouped_costs)
    d = len(rows[0])
    return d, {
        (i, j): Counter((row[i], row[j]) for row in rows)
        for i in range(d)
        for j in range(i + 1, d)
    }


def maximum_entropy(pairwise):
    # Uniform over all patterns has maximal entropy. Only use it if feasible.
    d, tables = pairwise
    for counts in tables.values():
        assert len(counts) == 4 and len(set(counts.values())) == 1
    return tuple(product((-1, 1), repeat=d))


@lru_cache(None)
def predict(patterns, observations):
    w = [1] * len(patterns)
    for i, winner in observations:
        w = [z * (17 if row[i] == winner else 3) for z, row in zip(w, patterns)]
    p = tuple(
        Fraction(
            sum(z * (17 if value == 1 else 3) for z, value in zip(w, col)), 20 * sum(w)
        )
        for col in zip(*patterns)
    )
    return p, tuple(int(q > Fraction(3, 5)) for q in p)
