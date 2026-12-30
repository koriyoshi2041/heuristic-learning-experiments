"""Check the paired design and recompute scores and station-level intervals."""

import csv
from pathlib import Path
import numpy as np

BASE = 2053780000
STARTS = 3
CONDITIONS = "normal delayturn gainbias together skew reverse".split()
EXPECTED = {
    "base": (82, 129),
    "hand": (82, 357),
    "matrix": (82, 320),
    "rank0": (82, 213),
    "rank1": (82, 247),
    "rank2": (82, 321),
    "rank3": (82, 337),
    "rank4": (81, 337),
    "rank6": (82, 345),
    "rand4": (82, 268),
    "random1": (82, 244),
    "random2": (82, 242),
    "random3": (82, 213),
    "random4": (82, 201),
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
    avg = np.mean([x for name, x in data.items() if name.startswith("rand")], axis=0)
    for ref, seed, expected in [
        (data["rand4"], 1783720, [5.45, 4.02, 6.87]),
        (avg, 582410, [7.09, 6.0, 8.07]),
    ]:
        delta = (data["rank4"] - ref)[:, :, 1:, 0]
        result = interval(delta, seed, 30000)
        assert np.allclose(result, expected)
        print(
            "Calibrated minus random (single draw, then five-draw average), steps and 95% interval",
            *result,
        )


if __name__ == "__main__":
    main()
