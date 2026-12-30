from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


import numpy as np
import selection as s
import replication

reference = read("compass_cal.csv")
for name, panels, n in [("compass", 8, 16), ("fresh", 24, 96)]:
    cal = read(name + "_cal.csv")
    choices = read(name + "_choices.csv")
    test = read(name + "_test.csv")
    assert len(choices) == panels * 8 and len(test) == 8 * 4 * 48
    assert len(cal) == 8 * n * (8 if name == "compass" else 2)
    assert not {r["seed"] for r in cal} & {r["seed"] for r in test}
    if name == "fresh":
        regenerated = replication.select(cal, reference)
    else:
        regenerated = []
        for label in ["pyramid", "ellipse"]:
            for mu in [0.076, 0.085, 0.094, 0.101]:
                for panel in range(panels):
                    trials = {}
                    for v in s.CANDIDATES + s.PROBES:
                        rows = [
                            r
                            for r in cal
                            if r["cone"] == label
                            and float(r["mu"]) == mu
                            and r["v"] == v
                            and (int(r["seed"]) - 95100) // 2 == panel
                        ]
                        assert len(rows) == 2
                        trials[v] = [
                            {
                                k: float(r[k])
                                for k in ["end", "err", "mu_l1", "mu_hat", "reward"]
                            }
                            for r in rows
                        ]
                    regenerated.append(
                        dict(cone=label, mu=mu, panel=panel, **s.decide(trials))
                    )
    assert len(regenerated) == len(choices)
    for item, expected in zip(regenerated, choices):
        assert {k: str(v) for k, v in item.items()} == expected
    conditions = sorted({(r["cone"], r["mu"]) for r in choices})
    assert len(conditions) == 8
    results = {}
    for cond in conditions:
        selected = [r for r in choices if (r["cone"], r["mu"]) == cond]
        assert len(selected) == panels
        matches = [r for r in test if (r["cone"], r["mu"]) == cond]
        assert len(matches) == 192
        for seed in {r["seed"] for r in matches}:
            group = [r for r in matches if r["seed"] == seed]
            assert len(group) == 4 and len({r["start"] for r in group}) == 1
            assert {r["v"] for r in group} == set(s.CANDIDATES)
        rates = np.array(
            [mean(int(r["end"]) for r in matches if r["v"] == v) for v in s.CANDIDATES]
        )
        for row in read(name + "_summary.csv"):
            k = row["method"]
            if k == "post_hoc":
                value = rates.max()
            elif k in s.CANDIDATES:
                value = rates[s.CANDIDATES.index(k)]
            else:
                value = mean(rates[int(r[k])] for r in selected)
            results.setdefault(k, []).append(value)
    for row in read(name + "_summary.csv"):
        k = row["method"]
        v = mean(results[k])
        assert abs(v - float(row["end"])) < 1e-6
        print(name, k, "mean final success", round(v * 100, 3))
