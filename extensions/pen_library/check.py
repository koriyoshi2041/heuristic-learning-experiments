from pathlib import Path
from statistics import mean
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


import numpy as np
from exact import outcomes
from offsets import LIB

names = ["slow", "smooth", "orig", "v05", "v15", "v04"]
priority = [names.index(n) for n in ["slow", "v05", "v04", "smooth", "v15", "orig"]]
g = np.zeros((7, 24, 6), int)
seen = set()
envs = {}
prefix = {}
for r in read():
    i = int(r["index"])
    s = int(r["seed"]) - 78503000
    m = names.index(r["name"])
    assert 0 <= i < 7 and 0 <= s < 24 and (i, s, m) not in seen
    seen.add((i, s, m))
    assert prefix.setdefault((i, s), r["prefix"]) == r["prefix"]
    cond = (float(r["weight"]), float(r["mu"]))
    assert envs.setdefault(i, cond) == cond
    assert int(r["warning"]) == 0 and int(r["duration"]) == 60
    ok = int(
        int(r["touch_ms"]) > 0
        and not r["ground_ms"]
        and int(r["steps"]) == 12000
        and abs(float(r["net"])) >= 10
    )
    assert int(r["full"]) == ok
    g[i, s, m] = ok
assert len(seen) == 1008
assert np.allclose(LIB["v15"], LIB["v15"][0]) and np.isclose(
    np.mean(LIB["v15"] ** 2) ** 0.5, 0.014
)
print("Counts per 24 releases", names)
for i in range(7):
    print(envs[i], g[i].sum(axis=0))
assert envs[4] == (1.08, 1.52) and g[4].sum(axis=0).tolist() == [1, 1, 0, 11, 18, 1]
assert [g[:, :, :k].max(axis=2).sum() for k in (3, 6)] == [109, 127]
for k, reps, target in [(3, 2, (58.75, 58.20)), (6, 1, (64.84, 63.56))]:
    obs = outcomes(g, list(range(k)), reps, priority)
    rates = tuple(round(100 * mean(f[key] for f in obs), 2) for key in ("late", "all"))
    assert rates == target
    print(k, "policies: later work and whole sequence percentages", rates)
print(
    "Best fixed policy in hindsight",
    names[g.sum((0, 1)).argmax()],
    round(100 * g.mean((0, 1)).max(), 2),
)
