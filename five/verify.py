"""Recompute the five task totals and two comparison panels from recorded outcomes."""

import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
START = 63497021
HORIZON = {"jepa": 980, "cube": 920, "pen": 940, "airpods": 760}
MAIN = {(t, "control"): 300 for t in HORIZON}
MAIN["jepa", "hard"] = 300
EXTERNAL = {
    (t, g): score
    for t, counts in {
        "jepa": (80, 73, 60),
        "cube": (80, 34, 10),
        "pen": (80, 52, 24),
        "airpods": (80, 65, 80),
    }.items()
    for g, score in zip(("clean", "mild", "strong"), counts)
}


def rows(name):
    for line in (ROOT / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
        yield json.loads(line)


def check_panel(name, expected, start, count):
    totals = dict.fromkeys(expected, 0)
    results = {}
    for r in rows(name):
        task, group, i = r["task"], r["group"], r["index"]
        key = (task, group, i)
        assert start <= i < start + count and key not in results, key
        assert all(
            len(p) == 7 and all(map(math.isfinite, p)) for p in r["end"].values()
        )
        passed = r["vmax"] <= 50 and r["steps"] == HORIZON[task] and r["final10"] == 10
        assert r["success"] is passed, key
        if group == "hard":
            passed = (
                passed
                and r["before"] == [True, True]
                and len(r["shift_mm"]) == 2
                and min(r["shift_mm"]) >= 20
            )
        results[key] = r
        totals[task, group] += int(passed)
    assert len(results) == count * len(expected) and totals == expected
    for (task, group), hits in totals.items():
        print(f"{name} {task} {group}  {hits}/{count}")
    return results


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled.")
    src = (ROOT / "controller.py").read_bytes().replace(b"\r\n", b"\n")
    assert len(src) == 5035
    assert (
        hashlib.sha256(src).hexdigest()
        == "b5ea626330b3c5489db3f2d12a0081629df0127ebb8895709b1506f8a7771948"
    )
    results = check_panel("episodes", MAIN, START, 300)
    shifts = [x for r in results.values() for x in r["shift_mm"]]
    assert len(shifts) == 600
    print(
        f"J displacement, mm  {min(shifts)} / {statistics.median(shifts)} / {max(shifts)} (min/median/max)"
    )

    pairs = list(rows("replay"))
    assert [p["index"] for p in pairs] == list(range(START, START + 24))
    for p in pairs:
        i = p["index"]
        live = results["jepa", "hard", i]
        assert p["clean"] == results["jepa", "control", i]["success"]
        assert p["feedback"] == live["success"]
        assert p["feedback_end"] == live["end"]["J"]
        assert p["displacements_mm"] == live["shift_mm"]
        assert len(bytes.fromhex(p["sha"])) == 32
        assert math.dist(p["replay_end"][:3], [-0.1335, -0.092, 0.012]) >= 0.02
    counts = [sum(p[k] for p in pairs) for k in ("clean", "replay", "feedback")]
    assert counts == [24, 0, 24]
    print("paired JEPA  clean 24/24  replay 0/24  feedback 24/24")
    check_panel("external", EXTERNAL, 0, 80)


if __name__ == "__main__":
    main()
