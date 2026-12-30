"""Replay frozen policies and post-hoc reassignment using NumPy and local CSVs only."""

from collections import Counter, defaultdict
import csv
from itertools import permutations, product
from math import factorial, prod
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STRATA = "LHMD"
A = [0.13, 0.24, 0.30, 0.34, 0.36, 0.38, 0.40, 0.416, 0.432]
L = [0.68, 0.695, 0.71, 0.725, 0.74, 0.76, 0.78]
CENTERS = np.array(
    list(
        product(
            [0.065, 0.185, 0.27, 0.32, 0.35, 0.37, 0.39, 0.408, 0.424, 0.44],
            [0.6725, 0.6875, 0.7025, 0.7175, 0.7325, 0.75, 0.77, 0.79],
        )
    )
)


def read(name):
    with (HERE / name).open() as fp:
        return list(csv.DictReader(fp))


def array(rows, keys):
    return np.array([[float(r[k]) for k in keys.split()] for r in rows])


def cells(x):
    return np.digitize(x[:, 0], A) * 8 + np.digitize(x[:, 1], L)


def weights(x):
    return np.exp(
        -0.5 * np.square((CENTERS[:, None, :] - x) / [0.015, 0.008]).sum(axis=2)
    )


def ends(rows):
    return array(rows, "uS vS uT vT").reshape(-1, 2, 2)


archive = read("archive.csv")
base = ends(archive)
w = weights(array(archive, "a L"))
ref = read("reference.csv")
z = ends(ref).reshape(9, 32, 2, 2)
assert all(int(r["archive"]) * 32 + int(r["idx"]) == i for i, r in enumerate(ref))
gaps = np.array([[{"+": 1, "-": -1, "0": 0}[c] for c in r["gaps"]] for r in archive])
old_grids = w @ gaps


def policy(shifts):
    # Translate only the along-target component, keeping each old lateral error.
    s, t = (np.hypot(base[:, :, 0] + shifts, base[:, :, 1]) < 0.05).T
    return w @ ((t & ~s).astype(int) - 2 * (s & ~t)) > 0


def bootstrap(delta):
    # Input order is L,H,M,D repeated four times. The unit is the whole table.
    by_group = np.array(delta).reshape(4, 4).T
    rng = np.random.default_rng(177021)
    draws = sum(rng.choice(row, (20000, 4)).sum(axis=1) for row in by_group)
    return np.round(np.quantile(draws, [0.025, 0.975]) * 100 / 1536, 5)


def totals(matrix):
    """Histogram of sums from all one-to-one assignments via a subset DP."""
    # Store consecutive counts as polynomial coefficients. Every partial
    # count is bounded by 15!, well inside the exact int64 range.
    assert factorial(len(matrix)) <= np.iinfo(np.int64).max
    minimum = matrix.min(axis=1)
    states = {0: np.array([1], dtype=np.int64)}
    width = 1
    for row in (matrix - minimum[:, None]).tolist():
        width += max(row)
        new = {}
        for used, hist in states.items():
            for j, value in enumerate(row):
                if used & (1 << j):
                    continue
                key = used | (1 << j)
                if key not in new:
                    new[key] = np.zeros(width, dtype=np.int64)
                new[key][value : value + len(hist)] += hist
        states = new
    bins = states[(1 << len(matrix)) - 1].tolist()
    result = Counter({i: n for i, n in enumerate(bins, int(minimum.sum())) if n})
    assert sum(result.values()) == factorial(len(matrix))
    return result


def describe(label, counts, observed):
    n = sum(counts.values())
    avg = sum(k * f for k, f in counts.items()) / n
    tail = sum(f for k, f in counts.items() if k >= observed)
    center = sum(
        f for k, f in counts.items() if abs(k - avg) >= abs(observed - avg) - 1e-10
    )
    levels = sorted(counts)
    cumulative = np.cumsum([counts[i] for i in levels])
    interval = [
        levels[i] for i in np.searchsorted(cumulative, n * np.array([0.025, 0.975]))
    ]
    print(
        label,
        "N",
        n,
        "mean",
        avg,
        "observed minus mean",
        observed - avg,
        "central 95% of assignments",
        interval,
        "upper incl. ties",
        tail,
        tail / n,
        "two-sided absolute centered tail",
        center,
        center / n,
    )
    return avg


def upper_bounds(ids, success, signals):
    """Retrospective ceilings on the observed jobs, restricted to the fixed grid."""

    def best(indices, n):
        counts = np.zeros((80, 2), int)
        for i in indices:
            np.add.at(counts, ids[i][:n], success[i, :, :n].T)
        return counts.max(axis=1).sum()

    groups = defaultdict(list)
    for i, bits in enumerate(signals):
        groups[bits].append(i)
    both = best(groups[(False, False)], 94)
    by_bits = sum(best(idx, 94) for idx in groups.values())
    static = best(range(16), 96)
    print("Post-hoc best shared grid with full outcome access (one action per cell):")
    print("15 double misses, first 94:", both, "/ 1410")
    print("16 tables, first 94, one grid per observed bit pair:", by_bits, "/ 1504")
    print("16 tables, all 96, one fixed grid:", static, "/ 1536")
    assert (both, by_bits, static) == (887, 971, 971)


def reassignment(names, matched, ids, success):
    # Condition on two failures. Each donor contributes one complete 80-bit
    # policy obtained ONLY from its own two signed errors at the same start.
    # All 94 jobs stay together; job i on table t keeps both recorded scores.
    d = len(names)
    values = np.zeros((d, d), int)
    for i, (cells_i, (s, t)) in enumerate(zip(ids, success)):
        values[i] = np.where(matched[:, cells_i[:94]], t[:94], s[:94]).sum(axis=1)
    observed = int(values.trace())
    print("\nPost-hoc, two misses", names, "observed", observed, "of", 94 * d)
    print("rows: job table, columns: donor policy in that order\n", values)
    assert d == 15 and observed == 904
    hist = totals(values)
    mean = describe("All tables (descriptive only)", hist, observed)
    assert np.isclose(mean, values.sum() / d)
    print("All donors except self, expected", (values.sum() - observed) / (d - 1))
    groups = [[i for i, n in enumerate(names) if n[0] == g] for g in STRATA]
    within = Counter({0: 1})
    no_self = 0
    for group, idx in zip(STRATA, groups):
        block = values[np.ix_(idx, idx)]
        n = len(idx)
        print(group, "tables", n, "own", block.trace(), "mean", block.sum() / n)
        no_self += (block.sum() - block.trace()) / (n - 1)
        # Enumerate each block explicitly; combine exactly by convolution.
        one = Counter(int(block[np.arange(n), p].sum()) for p in permutations(range(n)))
        assert one == totals(block)
        new = Counter()
        for i, f in within.items():
            for j, g in one.items():
                new[i + j] += f * g
        within = new
    assert sum(within.values()) == prod(factorial(len(g)) for g in groups)
    describe("Within stratum", within, observed)
    print("Within stratum except self, expected", no_self)


def main():
    cfgs = read("settings.csv")
    tests = read("feedback.csv")
    work = read("jobs.csv")
    assert len(work) == len({r["start"] for r in work}) == 1536
    assert {r["start"] for r in work}.isdisjoint(r["start"] for r in archive + ref)
    assert ref[15]["seed"] == "57100274"
    delta = z[:, :, :, 0] - z[0, :, :, 0]
    err = np.square(delta - np.median(delta, axis=1, keepdims=True)).mean(axis=(0, 2))
    four = err.reshape(4, 8).argmin(1) + 8 * np.arange(4)
    rng = np.random.default_rng(8026134)
    random = np.random.default_rng(57144)
    choices = defaultdict(list)
    success = []
    matched = []
    names = []
    indices = []
    double = []
    signals = []
    for j, c in enumerate(cfgs):
        n = c["id"]
        assert n == STRATA[j % 4] + f"{j // 4 + 1:02}"
        u, v = rng.random(2)
        pair = [
            (0.088 + 0.010 * u, 0),
            (0.098 + 0.011 * u, 0),
            (0.088 + 0.012 * u, 0.035 + 0.065 * v),
            (0.088 + 0.012 * u, 0.10 + 0.08 * v),
        ][j % 4]
        assert pair == (float(c["mu"]), float(c["lag"]))
        draws = random.choice(32, 4, replace=False)
        assert list(draws) == list(map(int, c["random"].split()))
        menu = {int(r["idx"]): r for r in tests if r["table"] == n}
        assert all(r["start"] == ref[i]["start"] for i, r in menu.items())
        offsets = {i: ends([r])[0, :, 0] - z[0, i, :, 0] for i, r in menu.items()}
        g = policy(offsets[15])
        assert "".join("ST"[int(v)] for v in g) == c["grid"]
        bits = array([menu[15]], "dS dT")[0] < 0.05
        signals.append(tuple(bits))
        rows = [r for r in work if r["table"] == n]
        x = array(rows, "a L")
        a = x[:, 0]
        assert len(rows) == 96 and (a < 0.448).all() and (x[:, 1] > 0.665).all()
        idx = cells(x)
        indices.append(idx)
        y = (array(rows, "dS dT") < 0.05).astype(int).T
        success.append(y)
        chosen = g[idx]
        assert np.array_equal(chosen, array(rows, "deployed").ravel())
        if not bits.any():
            double.append(j)
            names.append(n)
            matched.append(g)
        if n in ("L02", "D02"):
            # Selected retrospectively to illustrate the effect on shorter shots.
            sel = idx[:94] == 8
            print(
                n,
                "probe shortfalls (cm)",
                -100 * ends([menu[15]])[0, :, 0],
                "cell 8, S and T wins",
                y[:, :94][:, sel].sum(1),
                "out of",
                sel.sum(),
                "chosen",
                "ST"[int(g[8])],
            )
        near = np.square(z[:, 15] - ends([menu[15]])[0]).sum(axis=(1, 2)).argmin()
        by_angle = a.argsort(kind="stable").argsort() < chosen.sum()
        # In addition to the original 96-job comparison, rematch exactly on
        # just the first 94 jobs, excluding the two unserved jobs.
        first94 = by_angle.copy()
        first94[:94] = a[:94].argsort(kind="stable").argsort() < chosen[:94].sum()
        methods = dict(
            own=chosen,
            fixed=a < 0.38,
            old=np.zeros(96),
            new=np.ones(96),
            four=policy(np.median([offsets[i] for i in four], 0))[idx],
            random=np.mean([policy(offsets[i])[idx] for i in draws], axis=0),
            nearest=old_grids[idx, near] > 0,
            direction_bits=(a < 0.38) & (bits[1] >= bits[0]),
            constant_bits=np.full(96, bits[1] >= bits[0]),
            by_angle=by_angle,
            angle94=first94,
            random94=np.full(96, chosen[:94].mean()),
            pool9=old_grids[idx].mean(axis=1) > 0,
            original_grid=old_grids[idx, 0] > 0,
        )
        for k, m in methods.items():
            choices[k].append(m)
    s, t = np.array(success).transpose(1, 0, 2)
    delivered = np.where(choices["own"], t, s)[:, :94].sum(1)
    assert delivered.sum() == 984
    print(
        "Full work counts S only, T only, both, neither:",
        (s > t).sum(),
        (s < t).sum(),
        ((s + t) == 2).sum(),
        ((s + t) == 0).sum(),
    )
    print(
        "Paired differences in percentage points per 96-slot budget. Last columns use 96 common jobs unless marked 94-only."
    )
    for k, m in choices.items():
        a = np.array(m)
        cost = (
            0
            if k in ("fixed", "old", "new", "pool9", "original_grid")
            else 8
            if k == "four"
            else 2
        )
        wins = s + a * (t - s)
        score = wins[:, : 96 - cost].sum(1)
        diff = delivered - score
        print(
            k,
            "paid",
            score.sum(),
            "diff pp",
            round(diff.mean() * 100 / 96, 5),
            "95% paired",
            bootstrap(diff),
            "better/tie/worse",
            (diff > 0).sum(),
            (diff == 0).sum(),
            (diff < 0).sum(),
            "double-fail paid",
            score[double].sum(),
            "first94",
            wins[:, :94].sum(),
            "S count first94",
            (1 - a[:, :94]).sum(),
            ""
            if k in ("angle94", "random94")
            else f"full {wins.sum()} S count {(1 - a).sum()} S-only retained {((1 - a) * (s > t)).sum()} T-only retained {(a * (s < t)).sum()}",
        )
        if k == "fixed":
            assert score.sum() == 917
            print(
                "Fixed gains by stratum", diff.reshape(4, 4).sum(0), "per table", diff
            )
    upper_bounds(indices, np.array(success), signals)
    reassignment(
        names, np.array(matched), np.array(indices)[double], np.array(success)[double]
    )


if __name__ == "__main__":
    main()
