from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


from collections import defaultdict

for suite, reference in [
    ("car", {"car_v0": 0, "car_v1": 128, "car_v2": 128, "car_v3": 128, "car_v4": 128}),
    ("pend", {"pend_v0": 33, "pend_v1": 34, "pend_v2": 128}),
    (
        "moon",
        {"moon_v0": 0, "moon_v1": 8, "moon_v2": 113, "moon_v2a": 114, "moon_v2b": 8},
    ),
    (
        "wind",
        {
            f"moon_v{v}_{kind}": n
            for kind, counts in [
                ("calm", (116, 120, 118, 128)),
                ("wind", (31, 24, 41, 38)),
            ]
            for v, n in zip(("2a", "3", "4", "5"), counts)
        },
    ),
]:
    rows = read(suite + ".csv")
    start = 4000 if suite == "wind" else 2000
    assert len(rows) == len(reference) * 128
    for name, expected in reference.items():
        group = [z for z in rows if z["variant"] == name]
        assert len(group) == 128 and {int(z["seed"]) for z in group} == set(
            range(start, start + 128)
        )
        for r in group:
            if suite == "pend":
                ok = int(r["stable_tail"]) >= 40
            elif suite == "car":
                ok = int(r["terminated"])
            else:
                ok = int(r["safe"]) and float(r["score"]) >= 200
            assert ok == int(r["success"])
        n = sum(int(z["success"]) for z in group)
        assert n == expected
        print(
            name,
            n,
            "of 128, mean return",
            round(mean(float(z["score"]) for z in group), 2),
        )
g = defaultdict(list)
for r in read("balance.csv"):
    g[r["task"], r["policy"], float(r["power"]), int(r["lag"])].append(r)
assert len(g) == 35
for key, group in g.items():
    assert len(group) == 128 and {int(r["seed"]) for r in group} == set(
        range(967500, 967628)
    )
    assert all(int(r["success"]) == (r["reason"] == "ok") for r in group)
    print(
        key,
        sum(int(r["success"]) for r in group),
        "of 128, mean steps",
        round(mean(int(r["steps"]) for r in group), 2),
    )


def total(task, policy, lag):
    return sum(int(x["success"]) for x in g[task, policy, 1.0, lag])


assert [total("CartPole", a, 4) for a in ("brake", "slight")] == [71, 128]
assert [total("Acrobot", a, 3) for a in ("swing", "anticipate")] == [45, 128]
