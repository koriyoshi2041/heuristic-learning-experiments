"""Check the geometry of all recorded crossings and recompute paired race results."""

import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = (1, 2, 3, 4, 2)
PANELS = {
    "standard": (
        701000,
        32,
        70,
        dict(
            ppo_fixed=3,
            ppo_live=26,
            manual_fixed=1,
            manual_live=31,
            ppo_original=4,
            pid_original=2,
            racer_live=32,
        ),
    ),
    "short": (
        702000,
        16,
        42,
        dict(ppo_fixed=2, ppo_live=9, manual_fixed=1, manual_live=12),
    ),
    "exit_standard": (705000, 32, 70, dict(ppo_live=22, ppo_exit=28)),
    "exit_short": (706000, 32, 42, dict(ppo_live=15, ppo_exit=19)),
    "paired20": (
        41000,
        20,
        70,
        dict(
            ppo_fixed=2,
            ppo_live=16,
            manual_fixed=3,
            manual_live=19,
            ppo_original=2,
            pid_original=2,
        ),
    ),
    "race100": (
        250000,
        100,
        70,
        dict(racer_live=99, racer_fixed=3, ppo_original=4, pid_original=4),
    ),
}


def rows(name):
    with (HERE / (name + ".csv")).open(newline="") as fp:
        for row in csv.DictReader(fp):
            yield (row["panel"], int(row["seed"]), row["method"]), row


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    events = defaultdict(list)
    for key, row in rows("crossings"):
        n = len(events[key])
        assert int(row["sequence"]) == n + 1 and int(row["gate"]) == ORDER[n]
        coords = [
            [float(row[f"{when}_{axis}_m"]) for axis in "xyz"]
            for when in ("before", "after")
        ]
        a, b = coords
        assert all(math.isfinite(v) for point in coords for v in point)
        assert a[0] < 0 <= b[0]
        fraction = -a[0] / (b[0] - a[0])
        for axis in (1, 2):
            value = a[axis] + fraction * (b[axis] - a[axis])
            assert abs(value) <= 0.2, key
        t = int(row["step"])
        assert t > 0 and (not n or t > events[key][-1])
        events[key].append(t)
    starts = {}
    successes = defaultdict(dict)
    times = defaultdict(list)
    for key, row in rows("flights"):
        panel, seed, method = key
        base, count, radius, methods = PANELS[panel]
        assert method in methods and int(row["radius_cm"]) == radius
        scene = (row["pose"], row["layout"])
        assert starts.setdefault(seed, scene) == scene
        times_crossed = events.pop(key, [])
        assert len(times_crossed) == int(row["crossings"])
        steps = int(row["steps"])
        assert 0 < steps <= 1500 and all(t <= steps for t in times_crossed)
        finished = len(times_crossed) == len(ORDER)
        assert int(row["finished"]) == int(finished)
        if finished:
            assert steps == times_crossed[-1] + 1
            times[panel, method].append(times_crossed[-1] / 50)
        group = successes[panel, method]
        assert seed not in group
        group[seed] = finished
    assert not events
    for panel, (base, count, _, expected) in PANELS.items():
        for name, total in expected.items():
            group = successes[panel, name]
            n = 20 if panel == "race100" and name != "racer_live" else count
            assert (
                set(group) == set(range(base, base + n))
                and sum(group.values()) == total
            )
            print(
                f"{panel} {name}  {total}/{n}  mean finish {statistics.mean(times[panel, name]):.4f} s"
            )
        for left, right in [
            ("ppo_fixed", "ppo_live"),
            ("manual_fixed", "manual_live"),
            ("ppo_live", "ppo_exit"),
            ("racer_fixed", "racer_live"),
        ]:
            if left in expected and right in expected:
                a, b = successes[panel, left], successes[panel, right]
                delta = [int(b[i]) - int(a[i]) for i in sorted(a)]
                print(
                    f"  {left} to {right} on {len(delta)} matched starts  {delta.count(1)} gained, {delta.count(-1)} lost"
                )
                if panel == "standard" and left == "ppo_fixed":
                    assert (delta.count(1), delta.count(-1)) == (23, 0)


if __name__ == "__main__":
    main()
