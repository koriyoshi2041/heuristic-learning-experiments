"""Check the recorded marginals, forecasts and target costs independently."""

import csv
import itertools
import sys
from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean
from math import isclose

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "history"))
from cli import arguments


def check(data_dir):
    def read(name):
        with (data_dir / name).open() as f:
            return list(csv.DictReader(f))

    history = defaultdict(dict)
    for v in read("history.csv"):
        history[v["archive"], v["site"]][v["context"]] = (
            v["trace_seed"],
            v["misses_A"],
            v["misses_B"],
        )
    for k in (1, 2):
        for cols in itertools.combinations("XYZ", k):
            freq = [
                Counter(tuple(history[f, str(j)][x] for x in cols) for j in range(4))
                for f in ("1", "-1")
            ]
            assert freq[0] == freq[1] and len(freq[0]) == 2**k
    print("All six one- and two-input distributions of seeds and miss counts match.")
    hs = read("all_histories.csv")
    assert len(hs) == len({h["observed"] for h in hs}) == 43
    c = Counter()
    for h in hs:
        x, y = h["plus_actions"], h["minus_actions"]
        seq = h["observed"].split()
        nex = {s[0] for s in seq}
        assert {k for k, a, b in zip("XYZ", x, y) if a != b} == (
            set("XYZ") - nex if len(nex) == 2 else set()
        )
        for k in "XYZ":
            assert (h["plus_" + k] != h["minus_" + k]) == (
                len(nex) == 2 and k not in nex
            )
        if len(nex) == 2:
            (remaining,) = set("XYZ") - nex
            assert sorted(
                float(h[name + "_" + remaining]) for name in ("plus", "minus")
            ) == [0.3285, 0.6715]
        c[int(h["n"]), x != y] += 1
    assert c == {(0, False): 1, (1, False): 6, (2, False): 12, (2, True): 24}
    print("Exhaustive action and forecast comparisons:", c)
    sums = read("summary.csv")
    contrasts = read("comparisons.csv")
    used = set()
    for wave in ["1", "2"]:
        costs = defaultdict(list)
        data = read("wave" + wave + ".csv")
        assert len(data) == 6144
        assert Counter(int(row["block"]) for row in data) == Counter(
            {b: 48 for b in range(128)}
        )
        for row in data:
            i, j, t = row["order"]
            ix = "XYZ".index(t)

            def pair(k):
                a, b = (int(row[u + "_" + k]) for u in "AB")
                assert a != b
                return (a, b)

            for k in "XYZ":
                seed = row["seed_" + k]
                assert seed not in used
                used.add(seed)
            paid = sum(pair(i)) + sum(pair(j))
            assert paid == int(row["paid4"])
            for rel, m in [(1, "plus"), (-1, "minus")]:
                expected = (pair(i)[0] > pair(i)[1]) == (pair(j)[0] > pair(j)[1])
                assert (row[m][ix] == "B") == (expected == (rel == 1))
            assert row["pair"][ix] == "A"
            keep = "plus" if row["relation"] == "1" else "minus"
            other = "minus" if keep == "plus" else "plus"
            for k, tag in [
                ("matching", keep),
                ("opposite", other),
                ("none", "pair"),
                ("pair", "pair"),
                ("alwaysA", "pair"),
            ]:
                loss = pair(t)[row[tag][ix] == "B"]
                costs[k].append((loss, paid + loss))
        for k, values in costs.items():
            (s,) = [
                r
                for r in sums
                if r["wave"] == wave
                and r["method"] == k
                and r["stage"] == "2"
                and r["relation"] == "0"
            ]
            assert mean(x[0] for x in values) == float(s["misses"])
            assert mean(x[1] for x in values) == float(s["total5"])
        base = mean(a for a, b in costs["pair"])
        for method in ("matching", "opposite"):
            saving = base - mean(a for a, b in costs[method])
            (contrast,) = [
                x for x in contrasts if x["wave"] == wave and x["method"] == method
            ]
            assert isclose(float(contrast["saved_vs_pairs"]), saving)
            print(
                f"Run {wave}, {method}: {saving:+.2f} misses saved on the third input"
            )
        print("Wave", wave, "all five target costs and execution totals verified.")
    print("Unique fresh trace seeds:", len(used))


if __name__ == "__main__":
    check(arguments(__doc__, data="TWO").data)
