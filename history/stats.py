"""Read saved block scores and compute means and paired bootstrap intervals."""

import csv
import gzip
from collections import defaultdict
import numpy as np
from cli import arguments


def save(out_dir, file, keys, rows):
    with (out_dir / file).open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys.split())
        w.writerows(rows)


def means(data, out_dir):
    out = []
    effects = []
    checks = []
    for wave in [433612, 904522]:
        acc = defaultdict(list)
        with gzip.open(data / f"{wave}.csv.gz", "rt") as f:
            for row in csv.DictReader(f):
                key = (row["world"], row["history"], row["method"], int(row["k"]))
                assert len(acc[key]) == int(row["block"])
                acc[key].append(
                    [
                        float(row[q])
                        for q in "unseen all paid total16 changes belief mask".split()
                    ]
                )
                if key == ("kept", "paired", "fixed", 1):
                    checks.append(
                        [
                            wave,
                            row["block"],
                            int(row["learned"] == row["true"]),
                            int(row["other"] == row["alt"]),
                        ]
                    )
        assert len(acc) == 2 * 19 * 13
        boot = np.random.default_rng(wave).integers(128, size=(4000, 128))
        for key, rows in acc.items():
            assert len(rows) == 128
            out.append([wave, *key, *np.mean(rows, 0)[:-1]])
        for world in ["kept", "changed"]:
            for old in ["paired", "natural"]:
                for k in [1, 2, 4, 8, 12]:

                    def value(m):
                        return np.array(acc[world, old, m, k])

                    if old == "paired" and k == 1:
                        switches = np.array(
                            [
                                (int(a) ^ int(b)).bit_count()
                                for a, b in zip(
                                    value("fixed")[:, -1], value("other")[:, -1]
                                )
                            ]
                        )
                        print(wave, world, "avg disagreements", switches.mean())
                    for ref, target in [
                        ("fresh", "fixed"),
                        ("random", "fixed"),
                        ("other", "fixed"),
                        ("always_a", "fixed"),
                        ("shrink_rand", "shrink"),
                        ("diagonal", "shrink"),
                        ("fresh", "revise"),
                        ("fixed", "revise"),
                        ("shrink", "fixed"),
                    ]:
                        if old == "natural" and ref == "other":
                            continue
                        for metric, j in [("unseen", 0), ("all", 1), ("total16", 3)]:
                            delta = value(ref)[:, j] - value(target)[:, j]
                            effects.append(
                                [
                                    wave,
                                    world,
                                    old,
                                    k,
                                    ref,
                                    target,
                                    metric,
                                    delta.mean(),
                                    *np.percentile(delta[boot].mean(1), [2.5, 97.5]),
                                ]
                            )
    save(out_dir, "checks.csv", "wave block source_fit other_fit", checks)
    save(
        out_dir,
        "means.csv",
        "wave world history method k unseen all paid total16 changes belief_in_source",
        out,
    )
    save(
        out_dir,
        "effects.csv",
        "wave world history k reference candidate metric saving lo hi",
        effects,
    )
    print("correct groups", np.sum(np.array(checks, dtype=int)[:, 2:], 0))


if __name__ == "__main__":
    opts = arguments(
        __doc__, data="B", outputs=("means.csv", "checks.csv", "effects.csv")
    )
    means(opts.data, opts.out)
