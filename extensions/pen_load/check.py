"""Recompute decisions and compare the two fixed schedules with conditional smoothing."""

from pathlib import Path
import csv
import numpy as np
from smooth import choose


def main():
    with Path(__file__).with_name("measurements.csv").open() as f:
        rows = list(csv.DictReader(f))
    idx = {(int(r["seed"]), float(r["grams"]), int(r["blend"])): r for r in rows}
    assert len(rows) == len(idx) == 384
    outcome = np.zeros((2, 64, 3))
    smooth = np.zeros((64, 3), dtype=int)
    for i in range(64):
        seed = 23660000 + i
        for j, grams in enumerate((17.5, 35, 70)):
            ref = idx[seed, grams, 0]
            smooth[i, j] = choose(float(ref["median"]))
            for mode in (0, 1):
                r = idx[seed, grams, mode]
                assert r["eye"] == idx[seed, 35, 0]["eye"]
                assert r["median"] == ref["median"] and r["prefix"] == ref["prefix"]
                hit = int(
                    float(r["touched"]) > 0
                    and not r["ground"]
                    and not int(r["warning"])
                    and int(r["steps"]) == 12000
                    and abs(float(r["turns"])) >= 10
                )
                assert hit == int(r["full"])
                outcome[mode, i, j] = hit
    assert np.array_equal(smooth.sum(0), [59, 38, 8])
    straight, blend = outcome
    selected = np.where(smooth, blend, straight)
    assert np.array_equal(selected.sum(0), [53, 59, 56])
    p = smooth.mean(1, keepdims=True)
    shuffled = straight * (1 - p) + blend * p
    draws = np.random.default_rng(291230).integers(64, size=(20000, 64))
    print("Selected", int(selected.sum()), "of 192")
    for label, base, total, expected in [
        ("Fixed slow", straight, 163, [-0.52, 5.73]),
        ("Fixed smooth", blend, 161, [0.52, 6.77]),
        ("Random allocation, expected", shuffled, 161 + 1 / 3, [1.74, 5.56]),
    ]:
        assert np.isclose(base.sum(), total)
        delta = 100 * (selected - base).mean(1)
        interval = np.round(np.percentile(delta[draws].mean(1), [2.5, 97.5]), 2)
        assert np.allclose(interval, expected)
        print(
            label,
            f"{total:.2f} of 192, selection gain {delta.mean():+.2f} percentage points, 95% interval",
            *interval,
        )


if __name__ == "__main__":
    main()
