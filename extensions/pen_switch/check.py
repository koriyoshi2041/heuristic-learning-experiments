from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


import numpy as np
from detector import readparams
from offsets import LIB

w, h, b = readparams()
assert w.shape == (48, 44) and h == 12 and np.isfinite(w).all() and np.isfinite(b)
assert np.allclose(LIB["v15"], LIB["v15"][0])
data = read()
index = {(int(z["seed"]), z["cond"], z["mode"]): z for z in data}
assert len(index) == len(data) == 384
success = np.zeros((32, 3, 4), int)
modes = ("base", "fixed", "tempo", "react")
for i, seed in enumerate(range(76580000, 76580032)):
    for j, cond in enumerate(("up", "down", "normal")):
        group = [index[seed, cond, k] for k in modes]
        assert len({(r["eye"], r["phase"], r["step"], r["mu"]) for r in group}) == 1
        assert group[2]["fire"] == group[3]["fire"]
        if not int(group[3]["fire"]):
            assert group[0]["hash"] == group[2]["hash"] == group[3]["hash"]
        for m, r in enumerate(group):
            assert int(r["duration"]) == 60 and r["warning"] in ("0", "False")
            ok = int(
                float(r["touch_ms"]) > 0
                and not r["ground_ms"]
                and int(r["steps"]) == 12000
                and abs(float(r["net"])) >= 10
            )
            assert ok == int(r["full"])
            success[i, j, m] = ok
totals = success.sum(axis=0)
assert totals.tolist() == [[4, 19, 13, 17], [14, 0, 14, 13], [24, 24, 24, 24]]
assert (success[:, 2, 0] == success[:, 2, 3]).all()
print("Friction increase, decrease and unchanged. Columns", modes)
print(totals)
for i, method in enumerate(modes[:-1]):
    d = success[:, :2, 3] - success[:, :2, i]
    choice = np.random.default_rng(301251).integers(0, 32, (30000, 32))
    interval = np.percentile(d.mean(1)[choice].mean(1), [2.5, 97.5]) * 100
    print(
        "react vs",
        method,
        "gains",
        int((d > 0).sum()),
        "losses",
        int((d < 0).sum()),
        "percentage points",
        round(d.mean() * 100, 3),
        "95% interval",
        interval,
    )
    if i == 0:
        assert np.allclose(interval, [7.8125, 29.6875])
