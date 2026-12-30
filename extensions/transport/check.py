from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


data = read()
idx = {
    (int(r["mass"]), int(r["seed"]), int(r["episode"]), r["method"]): r for r in data
}
assert len(idx) == len(data) == 1024
for mass, seeds, totals in [
    (50, (7201, 7202, 7203), [(313, 373), (371, 384)]),
    (70, (9300,), [(76, 111), (106, 126)]),
]:
    pairs = {}
    for m, expected in zip(("vmas", "hold"), totals):
        rows = [idx[mass, s, i, m] for s in seeds for i in range(128)]
        assert all(
            0 < int(r["steps"]) <= 1900 and (int(r["done"]) or int(r["steps"]) == 1900)
            for r in rows
        )
        counts = tuple(
            sum(int(r["steps"]) <= t and int(r["done"]) for r in rows)
            for t in (1300, 1900)
        )
        assert counts == expected
        pairs[m] = [int(r["steps"]) for r in rows]
        print(
            mass,
            m,
            "deliveries by 1300 and 1900",
            counts,
            "mean steps and reward",
            round(mean(pairs[m]), 2),
            round(mean(float(r["reward"]) for r in rows), 2),
        )
    if mass == 50:
        assert all(a < b for a, b in zip(pairs["hold"], pairs["vmas"]))
