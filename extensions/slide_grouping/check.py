"""Replay the common eight trials, frozen decisions and continued work."""

import csv
from pathlib import Path
import numpy as np

from learner import region, Learner


def rows(name):
    with Path(__file__).with_name(name + ".csv").open() as f:
        return list(csv.DictReader(f))


def main():
    starts = rows("starts")
    cells = {r["seed"]: int(r["cell"]) for r in starts}
    assert len(starts) == len(cells) == 784
    test = {}
    for r in starts:
        seed = r["seed"]
        assert cells[seed] == region(float(r["a"]), float(r["L"]), int(r["sign"]))
        if r["split"] == "test":
            test[cells[seed], int(r["idx"])] = seed
    assert len(test) == 224
    orders = {(b, t): [] for b in range(20) for t in ("random", "work")}
    for r in rows("orders"):
        order = orders[int(r["batch"]), r["source"]]
        assert len(order) == int(r["order"])
        order.append(r["seed"])
    assert not set(test.values()).intersection(i for o in orders.values() for i in o)
    measured = rows("measurements")
    score = {
        (r["table"], r["seed"]): [int(float(r["d" + m]) < 0.05) for m in "TS"]
        for r in measured
    }
    assert len(score) == len(measured) == 9 * len(starts)
    expected = {"pooled": 42.72, "angle": 45.21, "side": 41.25, "length": 42.46}
    frozen = np.zeros((len(expected), 20, 16, 14))
    earned = np.zeros((len(expected), 20))
    tables = "U F1 F2 F3 F4 D1 D2 D3 E".split()
    for t in tables:
        for b in range(20):
            trials = orders[b, "random"]
            seen = {cells[i] for i in trials}
            assert len(seen) == len(trials) == 4 and len(orders[b, "work"]) == 24
            assert {(c // 8, c // 2 % 2) for c in seen} == {
                (0, 0),
                (0, 1),
                (1, 0),
                (1, 1),
            }
            for k, cue in enumerate(expected):
                rule = Learner(cue)
                for i in trials:
                    for m in (0, 1):
                        y = score[t, i][m]
                        earned[k, b] += y
                        rule.observe(cells[i], m, y)
                for (cell, j), seed in test.items():
                    if cell not in seen:
                        frozen[k, b, cell, j] += score[t, seed][rule.choose(cell)]
                for i in orders[b, "work"]:
                    m = rule.choose(cells[i])
                    y = score[t, i][m]
                    earned[k, b] += y
                    rule.observe(cells[i], m, y)
    frozen *= 100 / (9 * 12)
    earned /= 9
    for i, (name, value) in enumerate(expected.items()):
        rate = frozen[i].sum(axis=1).mean()
        print(
            name,
            f"{rate:.2f}% on unseen regions, {earned[i].mean():.2f} successes in 32 shots",
        )
        assert round(rate, 2) == value
    rng = np.random.default_rng(29712026)
    bw = rng.multinomial(20, [1 / 20] * 20, size=5000) / 20
    cw = rng.multinomial(14, [1 / 14] * 14, size=(5000, 16)) / 14
    gain = np.einsum("nb,bcr,ncr->n", bw, frozen[1] - frozen[0], cw, optimize=True)
    for name, samples, expect in [
        ("percentage points", gain, [1.26, 3.81]),
        ("successes", bw @ (earned[1] - earned[0]), [0.37, 0.97]),
    ]:
        interval = np.round(np.percentile(samples, [2.5, 97.5]), 2)
        assert np.allclose(interval, expect)
        print("Angle minus pooled, 95% interval", name, *interval)


if __name__ == "__main__":
    main()
