from pathlib import Path
from statistics import median
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


data = read()
index = {(r["task"], r["version"], int(r["seed"])): r for r in data}
assert len(index) == len(data) == 944
for task, n, versions in [
    ("stick-push", 32, {"0": 0, "1": 32, "hold": 32}),
    ("stick-pull", 64, {"0": 15, "3": 59, "5": 64, "hold": 18}),
    ("box-close", 48, {"0": 24, "3": 48, "hold": 39}),
    ("pick-place-wall", 32, {"0": 31, "1": 32}),
    ("shelf-place", 32, {"0": 12, "1": 32, "hold": 30}),
    ("peg-insert-side", 32, {"expert": 19, "v2": 32, "upstream": 32}),
    ("assembly", 32, {"expert": 32, "v2": 32}),
    ("disassemble", 32, {"expert": 31, "v3": 32}),
    ("peg-depth", 32, {"push": 1, "v2": 32}),
]:
    seeds = {s for k, v, s in index if k == task}
    assert len(seeds) == n
    for s in seeds:
        assert len({index[task, v, s]["start"] for v in versions}) == 1
        if task == "peg-depth":
            assert index[task, "push", s]["first"] == index[task, "v2", s]["first"]
    for v, expected in versions.items():
        group = [index[task, v, s] for s in seeds]
        assert all(
            int(r["steps"]) == 500
            and int(r["last50"]) <= int(r["final"]) <= int(r["ever"])
            for r in group
        )
        result = sum(int(r["final"]) for r in group)
        assert result == expected
        print(
            task,
            v,
            "ever, final, total, median first success",
            sum(int(r["ever"]) for r in group),
            result,
            n,
            median(int(r["first"]) for r in group if int(r["ever"])),
        )
