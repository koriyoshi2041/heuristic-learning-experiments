from pathlib import Path
from statistics import median
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


records = read()
idx = {(r["task"], r["version"], r["seed"]): r for r in records}
assert len(idx) == len(records) == 1664
for task, n, versions in [
    ("push", 128, {"0": 48, "1": 125, "3": 128}),
    ("pick", 128, {"0": 128, "1": 128}),
    ("slide", 512, {"1": 317, "8": 501}),
]:
    seeds = {s for k, _, s in idx if k == task}
    assert len(seeds) == n
    for seed in seeds:
        assert len({idx[task, v, seed]["start"] for v in versions}) == 1
    for v, expected in versions.items():
        q = [idx[task, v, s] for s in seeds]
        assert all(
            int(r["steps"]) == 50
            and int(r["ever"]) == (int(r["hit_steps"]) > 0)
            and int(r["final"]) == (float(r["distance"]) < 0.05)
            for r in q
        )
        result = sum(int(r["final"]) for r in q)
        m = median(int(r["first"]) for r in q if int(r["ever"]))
        print(task, v, result, "of", n, "median first hit among hits", m)
        assert result == expected
        if task == "pick":
            assert m == {"0": 20, "1": 17}[v]
single = read("single.csv")
assert len(single) == len({r["seed"] for r in single}) == 52
for r in single:
    pair = idx["slide", "8", r["seed"]]
    assert (pair["start"], pair["final"], pair["distance"]) == (
        r["start"],
        r["paired_final"],
        r["paired_distance"],
    )
assert [sum(int(r[k]) for r in single) for k in ["final", "paired_final"]] == [23, 43]
print("Single strike and re-aim on 52 selected starts", 23, 43)
