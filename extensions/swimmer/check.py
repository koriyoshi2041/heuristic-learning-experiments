from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


allrows = []
for label, labels in [
    ("holdout", {"wave": 232.91, "steer": 356.12, "minari": 316.29}),
    (
        "replication",
        {"pulse": -49.39, "blind": 150.28, "steer": 355.95, "minari": 315.67},
    ),
]:
    data = read(label + ".csv")
    index = {(r["seed"], r["policy"]): r for r in data}
    seeds = {r["seed"] for r in data}
    assert len(index) == len(data) == 40 * len(labels) and len(seeds) == 40
    assert all(int(r["steps"]) == 1000 for r in data)
    for key, expected in labels.items():
        value = mean(float(index[seed, key]["return"]) for seed in seeds)
        assert round(value, 2) == expected
        print(label, key, round(value, 2))
    assert all(
        float(index[seed, "steer"]["return"]) > float(index[seed, "minari"]["return"])
        for seed in seeds
    )
    allrows.extend(data)
assert len({r["seed"] for r in allrows}) == 80
for method, expected in [
    ("steer", [356.04, 14.25, 0.83]),
    ("minari", [315.98, 12.64, 5.08]),
]:
    values = [
        round(mean(float(r[col]) for r in allrows if r["policy"] == method), 2)
        for col in ["return", "dx", "max_drift"]
    ]
    print(method, "return, forward displacement, peak lateral drift", values)
    assert values == expected
