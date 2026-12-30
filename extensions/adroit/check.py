from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent


def read(name="scores.csv"):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


for task, fn, initial, n, labels in [
    (
        "Hammer",
        "hammer_holdout.csv",
        10000,
        64,
        {"fixed": (35, 34), "feedback": (64, 64)},
    ),
    (
        "Door",
        "door_holdout.csv",
        10000,
        48,
        {"direct": (19, 19), "hook": (46, 22), "feedback": (48, 48)},
    ),
    (
        "Relocate",
        "relocate_final.csv",
        20000,
        64,
        {"center": (1, 1), "feedback": (64, 46), "steady": (64, 64)},
    ),
]:
    rows = read(fn)
    index = {(int(r["seed"]), r["mode"]): r for r in rows}
    assert len(index) == len(rows) == n * len(labels)
    assert all(
        r["task"] == task
        and int(r["last"]) <= int(r["success_steps"]) <= 200
        and (int(r["first"]) > 0) == (int(r["success_steps"]) > 0)
        for r in rows
    )
    for seed in range(initial, initial + n):
        assert len({index[seed, mode]["initial"] for mode in labels}) == 1
    for mode, expected in labels.items():
        q = [r for r in rows if r["mode"] == mode]
        result = sum(int(r["first"]) > 0 for r in q), sum(int(r["last"]) for r in q)
        print(task, mode, "ever and final", *result, "of", n)
        assert result == expected
