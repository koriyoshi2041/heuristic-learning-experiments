"""Recompute choices, endpoint scores, and paired intervals from archived measurements."""

import numpy as np
from selector import PROGRAMS, choose, rows, utility


def main():
    values = utility()
    fixed = max(values, key=lambda name: round(float(values[name].mean()), 10))
    assert fixed == "R1" and len(values) == 14
    records = rows("outcomes")
    lookup = {(r["stage"], int(r["seed"]), r["name"]): r for r in records}
    routes = rows("decisions")
    decisions = {(r["stage"], int(r["seed"])): r for r in routes}
    assert len(lookup) == len(records) == 2560 and len(decisions) == len(routes) == 160
    for stage in ("clean", "shift"):
        usage = []
        scores = []
        for seed in range(80317000, 80317080):
            r = decisions[stage, seed]
            assert r["eye"] == decisions["clean", seed]["eye"]
            eligible = int(r["eligible"])
            p = np.array([float(r[f"p{i}"]) for i in range(5)])
            assert np.isclose(p.sum(), 1) and (p >= 0).all()
            name = choose(p, values) if eligible else "orig"
            assert r["all"] == name
            if eligible:
                usage.append(name)
            full = {}
            ref = lookup[stage, seed, name]
            for arm in (*values, "erase", "redraw"):
                a = lookup[stage, seed, arm]
                assert a["eye"] == r["eye"] and a["prefix"] == r["prefix"]
                assert all(a[k] == ref[k] for k in ("w", "mu", "com", "phase"))
                assert eligible == (int(a["steps"]) >= 192)
                score = int(
                    not int(a["warning"])
                    and np.isfinite(float(a["net"]))
                    and int(a["touch_ms"]) > 0
                    and not a["ground_ms"]
                    and int(a["steps"]) == 12000
                    and abs(float(a["net"])) >= 10
                )
                assert score == int(a["full"])
                full[arm] = score
                reused = arm in ("erase", "redraw") and (
                    not eligible or not any(PROGRAMS[name]["b"])
                )
                assert int(a["reused"]) == reused
                if reused:
                    assert dict(a, name=name, reused="0") == ref
            scores.append(
                [
                    full["orig"],
                    full[fixed],
                    full[name],
                    full["erase"],
                    full["redraw"],
                    full["H1"],
                    max(full[x] for x in values),
                ]
            )
        outcomes = np.array(scores)
        orig, baseline, selected, erased, redrawn, h1, possible = outcomes.T
        tally = outcomes.sum(0).tolist()
        print(
            stage,
            "original, R1, selected, erased, redrawn, H1, hindsight coverage",
            tally,
        )
        if stage == "clean":
            assert tally[:5] == [66, 66, 66, 66, 55] and len(usage) == 74
            assert np.array_equal(selected, erased)
            continue
        assert tally == [19, 36, 40, 31, 25, 40, 54]
        missed = (possible == 1) & (selected == 0)
        assert (len(usage), len(set(usage)), usage.count("H1")) == (70, 5, 0)
        assert missed.sum() == 14 and h1[missed].sum() == 10
        print("H1 was selected 0/70 times and succeeded on 10/14 missed opportunities.")
        rng = np.random.default_rng(9761391)
        idx = np.concatenate(
            [rng.integers(0, 20, (30000, 20)) * 4 + i for i in range(4)], axis=1
        )
        for ref, control, expected in (
            ("R1", baseline, [-3.75, 13.75]),
            ("erase", erased, [0, 22.5]),
        ):
            diff = selected - control
            interval = np.percentile(diff[idx].mean(1) * 100, [2.5, 97.5])
            assert np.allclose(interval, expected)
            if ref == "erase":
                assert ((diff > 0).sum(), (diff < 0).sum()) == (15, 6)
            print(
                f"Selected minus {ref} in percentage points {100 * diff.mean():+.2f}, 95% CI {interval}"
            )


if __name__ == "__main__":
    main()
