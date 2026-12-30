"""Synthetic boards. Rule identity stays on the generator and judge side."""

import random
import time

import hashlib, json
SEEDS = tuple(range(6122901, 6122907))

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

# Order of truth values is 00,01,10,11. Orientations are specified geometrically.
LOGIC = ("0001", "0111", "0110", "0010", "0100", "1000", "1110", "1001", "1101", "1011")


def families():
    rng = random.Random(SEEDS[0])
    directions = list(range(8))
    gates = list(range(10))
    rng.shuffle(directions)
    rng.shuffle(gates)
    blocks = [[], []]
    for i, d in enumerate(directions):
        for j, g in enumerate(gates):
            blocks[(i + j) % 2].append((d, g))
    return blocks


def panel(n, rng):
    # Random ink fields with small patches. The two panels have independent densities.
    rate = rng.uniform(0.16, 0.84)
    a = [[int(rng.random() < rate) for _ in range(n)] for _ in range(n)]
    for _ in range(rng.randint(1, 5)):
        h, w = rng.randint(1, n // 3), rng.randint(1, n // 3)
        r, c = rng.randint(0, n - h), rng.randint(0, n - w)
        color = rng.randrange(2)
        for i in range(r, r + h):
            a[i][c : c + w] = [color] * w
    return a


def board(rng):
    n = rng.choice((12, 16, 20))
    a, b = panel(n, rng), panel(n, rng)
    return [s + [8] + t for s, t in zip(a, b)]


def render(x, recipe):
    d, g = recipe
    n = len(x)

    def pixel(r, c):
        i, j = (
            (r, c),
            (r, n - 1 - c),
            (n - 1 - r, c),
            (n - 1 - r, n - 1 - c),
            (c, r),
            (c, n - 1 - r),
            (n - 1 - c, r),
            (n - 1 - c, n - 1 - r),
        )[d]
        return int(LOGIC[g][2 * x[r][c] + x[i][n + 1 + j]])

    return [[pixel(r, c) for c in range(n)] for r in range(n)]


def materialize(which):
    rng = random.Random(SEEDS[1 if which == 0 else 3])
    recipes = families()[which] * (32 if which == 0 else 3)
    rng.shuffle(recipes)
    questions, labels, hashes = {}, {}, set()
    for i, recipe in enumerate(recipes):
        key = ("H" if which == 0 else "T") + str(i + 1).zfill(4)
        # The two query boards receive no answers in this routine.
        xs = [board(rng) for _ in range(2 if which == 0 else 4)]
        for x in xs:
            h = fingerprint(x)
            assert h not in hashes
            hashes.add(h)
        questions[key] = {
            "train": [{"input": x, "output": render(x, recipe)} for x in xs[:2]],
            "test": [{"input": x} for x in xs[2:]],
        }
        labels[key] = recipe
    return questions, labels, hashes
