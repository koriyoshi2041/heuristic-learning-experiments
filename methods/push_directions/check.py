"""Check the paired design and recompute scores and station-level intervals."""

import csv
from pathlib import Path
import numpy as np

BASE = 1776370000
STARTS = 7
CONDITIONS = "normal rotate coupled change".split()
EXPECTED = {
    "base": (195, 547),
    "shuffle128": (195, 493),
    "rank1": (195, 536),
    "rank8": (194, 576),
    "rank32": (194, 578),
    "rank128": (195, 578),
    "rank512": (195, 582),
    "rank2048": (195, 576),
    "full": (195, 580),
    "angle": (195, 580),
}


def load():
    with Path(__file__).with_name("measurements.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    idx = {
        (int(r["station"]), int(r["start"]), r["condition"], r["method"]): r
        for r in rows
    }
    assert len(rows) == len(idx) == 28 * STARTS * len(CONDITIONS) * len(EXPECTED)
    data = {m: np.zeros((28, STARTS, len(CONDITIONS), 2), dtype=int) for m in EXPECTED}
    for s in range(28):
        for j in range(STARTS):
            signatures = set()
            for c, condition in enumerate(CONDITIONS):
                for method, x in data.items():
                    r = idx[s, j, condition, method]
                    assert int(r["seed"]) == BASE + 100 * s + j
                    signatures.add(r["signature"])
                    steps, end = int(r["steps"]), int(r["end"])
                    assert end in (0, 1) and end <= steps <= 49 + end
                    x[s, j, c] = [steps, end]
            assert len(signatures) == 1
    print(
        "Method, ordinary successes, disturbed successes, mean steps in target under disturbance"
    )
    for m, x in data.items():
        pair = x[:, :, 0, 1].sum(), x[:, :, 1:, 1].sum()
        assert pair == EXPECTED[m]
        print(m, *pair, round(x[:, :, 1:, 0].mean(), 3))
    return data


def interval(delta, seed, n):
    station = delta.mean(axis=(1, 2))
    draws = np.random.default_rng(seed).integers(0, 28, (n, 28))
    limits = np.percentile(station[draws].mean(1), [2.5, 97.5])
    return np.round([station.mean(), *limits], 2)


def main():
    data = load()
    diff = data["rank128"] - data["base"]
    assert not diff[:, :, 0, 1].any()
    steps, success = diff[:, :, 1:, 0], diff[:, :, 1:, 1]
    assert ((success > 0).sum(), (success < 0).sum()) == (36, 5)
    assert (steps.mean(axis=(1, 2)) > 0).sum() == 27
    for label, d, expected in [
        ("steps", steps, [3.63, 2.83, 4.48]),
        ("percentage points", 100 * success, [5.27, 2.04, 9.01]),
    ]:
        result = interval(d, 1229135, 10000)
        assert np.allclose(result, expected)
        print(
            "128 minus baseline under disturbance",
            label,
            "mean and 95% interval",
            *result,
        )


if __name__ == "__main__":
    main()
