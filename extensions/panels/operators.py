"""Named program space and shared, coarse observations. Never import task recipes."""

import numpy as np

DIRECTIONS = (
    "identity",
    "mirror_lr",
    "mirror_ud",
    "turn_180",
    "transpose",
    "turn_ccw",
    "turn_cw",
    "anti_transpose",
)
GATES = (
    "and",
    "or",
    "xor",
    "left_only",
    "right_only",
    "nor",
    "nand",
    "equal",
    "left_implies_right",
    "right_implies_left",
)
CODES = tuple(range(1, 81))
TERMS = (
    "centroid",
    "density",
    "precision",
    "bound",
    "corr",
    "occupancy",
    "absolute",
    "high_visibility",
    "row_col",
    "strongest",
    "weak_centroid",
    "weak_corr",
)


def name(j):
    return (
        "copy_left" if j == 0 else DIRECTIONS[(j - 1) % 8] + "." + GATES[(j - 1) // 8]
    )


def orient(x, d):
    if d == 0:
        return x
    if d == 1:
        return x[:, ::-1]
    if d == 2:
        return x[::-1, :]
    if d == 3:
        return x[::-1, ::-1]
    if d == 4:
        return x.T
    if d == 5:
        return np.rot90(x)
    if d == 6:
        return np.rot90(x, -1)
    if d == 7:
        return x[::-1, ::-1].T
    raise ValueError(d)


def gate(a, b, g):
    if g == 0:
        return a & b
    if g == 1:
        return a | b
    if g == 2:
        return a ^ b
    if g == 3:
        return a & (1 - b)
    if g == 4:
        return (1 - a) & b
    if g == 5:
        return 1 - (a | b)
    if g == 6:
        return 1 - (a & b)
    if g == 7:
        return 1 - (a ^ b)
    if g == 8:
        return (1 - a) | b
    if g == 9:
        return a | (1 - b)
    raise ValueError(g)


def program(x, j):
    n = len(x)
    a = x[:, :n]
    if j == 0:
        return a
    return gate(a, orient(x[:, n + 1 :], (j - 1) % 8), (j - 1) // 8)


def arrays(q):
    return (
        [(np.array(z["input"], int), np.array(z["output"], int)) for z in q["train"]],
        [np.array(z["input"], int) for z in q["test"]],
    )


def fits(pairs, j):
    return all(np.array_equal(program(x, j), y) for x, y in pairs)


def coarse(x, y):
    """4x4 counts. No candidate is applied to any full panel in this step."""
    n = len(x)
    a, b = x[:, :n], x[:, n + 1 :]
    block = n // 4
    assert n == block * 4 and block >= 3

    def pool(v):
        return v.reshape(4, block, 4, block).sum((1, 3)).astype(float)

    return (
        pool(b),
        np.array([[pool((a == i) & (y == j)) for j in range(2)] for i in range(2)]),
        block**2,
    )


def evidence(summary):
    """For each truth table, infer only regional counts where the second bit is observable."""
    b, ay, m = summary
    rate = b.sum() / (16 * m)
    right = np.stack([orient(b, d) for d in range(8)]).reshape(8, -1)
    seen = np.zeros((10, 16))
    ones = np.zeros((10, 16))
    constant_errors = np.zeros(10)
    for g in range(10):
        for a in (0, 1):
            y0, y1 = gate(a, 0, g), gate(a, 1, g)
            if y0 == y1:
                constant_errors[g] += ay[a, 1 - y0].sum()
            else:
                seen[g] += ay[a].sum(0).ravel()
                ones[g] += ay[a, y1].ravel()
    # Orientations preserve the right panel's total. Within each gate prefer the
    # pose supported by its observable regions. No gate/pose pair is discarded.
    v = seen.sum(1)
    o = ones.sum(1)
    impossible = (
        constant_errors
        + np.maximum(o - b.sum(), 0)
        + np.maximum(v - o - (m * 16 - b.sum()), 0)
    )
    mismatch = np.abs(o - rate * v) / np.sqrt(1 + v * rate * (1 - rate))
    return impossible, mismatch, measure(right, seen, ones, m, rate)


def measure(right, seen, ones, m, rate):
    """Features of 16 regional counts, one row per gate and proposed pose."""
    r = right[None, :, :]
    s, z = seen[:, None, :], ones[:, None, :]
    density = r / m
    visible = z / np.maximum(s, 1)
    delta = visible - density
    confidence = s / m
    fraction = confidence.mean(-1)
    weighted = (delta**2 * confidence).sum(-1)
    precision = (delta**2 * s / (1 + (m - s))).sum(-1)
    bound = (np.maximum(z - r, 0) + np.maximum((s - z) - (m - r), 0)).sum(-1)
    # Excess ink against the global mean handles partially hidden regions.
    u = density - rate
    w = (z - s * rate) / m

    def cosine(a, b):
        return (a * b).sum(-1) / np.sqrt(1e-12 + (a * a).sum(-1) * (b * b).sum(-1))

    axis = np.arange(4) - 1.5
    coord = np.stack([np.repeat(axis, 4), np.tile(axis, 4)], axis=1)
    center = cosine(u @ coord, w @ coord)
    corr = cosine(u, w)

    def margins(x):
        grid = x.reshape(*x.shape[:-1], 4, 4)
        return np.concatenate([grid.sum(-1), grid.sum(-2)], axis=-1)

    rowcol = cosine(margins(u), margins(w))
    return np.stack(
        [
            center,
            -weighted,
            -precision,
            -bound,
            corr,
            (u * w).sum(-1),
            -(np.abs(delta) * confidence).sum(-1),
            -(delta**2 * confidence**2).sum(-1),
            rowcol,
            -(np.abs(delta) * confidence).max(-1),
            center * (1 - fraction),
            corr * (1 - fraction),
        ],
        axis=-1,
    )


def ordering(arm, before, after, weights):
    # All policies use the same ten gate priorities, from both visible examples.
    bad = before[0] + after[0]
    dev = before[1] + after[1]
    gates = sorted(range(10), key=lambda g: (bad[g], dev[g], g))
    x, y = before[2], after[2]
    total = x + y
    if arm == "count":
        score = np.zeros((10, 8))
    elif arm == "fixed":
        score = total[:, :, 0]
    elif arm == "block":
        score = total[:, :, 1]
    elif arm == "precision":
        score = total[:, :, 3] * 10000 + total[:, :, 2]
    else:
        key = arm.removesuffix("_pre")
        learned = (x if arm.endswith("_pre") else total) @ np.asarray(weights[key])
        score = 0.25 * total[:, :, 0] + learned
    return [
        1 + g * 8 + d
        for g in gates
        for d in sorted(range(8), key=lambda d: -score[g, d])
    ]
