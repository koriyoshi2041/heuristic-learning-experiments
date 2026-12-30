from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


results = {}
batches = {}
for path in sorted(ROOT.glob("*.csv")):
    batch, task = path.stem.split("_", 1)
    task = task.replace("box_tqc", "box")
    rows = read(path)
    n = 8 if task.startswith("walker_") else 40
    methods = {r["policy"] for r in rows}
    assert len(rows) == len(methods) * n
    for method in sorted(methods):
        q = {int(r["seed"]): r for r in rows if r["policy"] == method}
        assert len(q) == n
        assert batches.setdefault((batch, n), set(q)) == set(q)
        assert (batch, task, method) not in results
        results[batch, task, method] = q
        print(
            batch,
            task,
            method,
            n,
            "mean return",
            round(mean(float(r["return"]) for r in q.values()), 2),
        )
assert not batches["holdout", 40] & batches["replication", 40]
assert not (batches["replication", 40] | batches["holdout", 40]) & batches["fresh", 40]


def both(task, method):
    return [
        r for b in ["holdout", "replication"] for r in results[b, task, method].values()
    ]


for method, expected in [("gym", 6), ("feedback", 77), ("sb3", 80)]:
    q = both("box", method)
    assert len(q) == 80 and sum(r["finish"] == "True" for r in q) == expected
    print("BipedalWalker", method, "finishes", expected)
for task in ("quadruped_walk", "quadruped_run"):
    for name, num in [("fixed", 9), ("ready", 40)]:
        q = results["replication", task, name]
        passes = sum(
            float(r["end_up"]) > 0.8 and float(r["end_speed"]) > 0.5 for r in q.values()
        )
        assert passes == num
        print(task, name, "upright and moving", passes)
for b in ("holdout", "replication"):
    a = results[b, "Hopper-v5", "switch"]
    base = results[b, "Hopper-v5", "linear"]
    assert all(float(a[i]["return"]) > float(base[i]["return"]) for i in a)
for name, v in [("drift", 70.88), ("steer", 3.36), ("march", 2.33)]:
    dx = mean(abs(float(r["dy"])) for r in results["holdout", "Ant-v5", name].values())
    assert round(dx, 2) == v
    print("Ant", name, "mean absolute lateral displacement", round(dx, 2))
