"""Recompute decisions and losses from the stored trace seeds and miss counts."""

import csv
import gzip
import json
from cli import arguments
from statistics import mean
from math import isclose


def read(f):
    with f.open() as src:
        return list(csv.DictReader(src))


def sign(x, k):
    return 1 if (x & k).bit_count() % 2 else -1


def check(old, q):
    for x in range(16):
        assert sorted(tuple(row[x]) for row in old) == sorted(
            tuple(row[x]) for row in q
        )


def main(P):
    saved = read(P / "means.csv")
    effects = read(P / "effects.csv")
    for wave in [433612, 904522]:
        with gzip.open(P / f"{wave}.csv.gz", "rt") as f:
            scores = {
                (int(t["block"]), t["world"], t["method"]): t
                for t in csv.DictReader(f)
                if t["k"] == "1"
                and t["history"] == "paired"
                and t["method"] in ["fixed", "other", "fresh"]
            }
        assert len(scores) == 128 * 2 * 3
        with gzip.open(P / f"{wave}.jsonl.gz", "rt") as f:
            data = [json.loads(t) for t in f]
        assert len(data) == 128
        assert {int(unit["block"]) for unit in data} == set(range(128))
        assert all(unit["wave"] == wave for unit in data)
        for unit in data:
            x = unit["order"][0]
            for name in ["other", "random"]:
                check(unit["old"], unit[name])
            check(unit["natural"], unit["shuffled_natural"])
            for env in ["kept", "changed"]:
                _, a, b = unit[env]["observations"][0]
                tables = []
                for name, mask in [
                    ("fixed", unit["source"]),
                    ("other", unit["shift"]),
                    ("fresh", None),
                ]:
                    r = scores[unit["block"], env, name]
                    assert (
                        int(r["learned"]) == unit["source"]
                        and int(r["other"]) == unit["shift"]
                    )
                    table = [
                        int((a - b) * sign(x, mask) * sign(j, mask) > 0)
                        if mask
                        else int(a > b and j == x)
                        for j in range(16)
                    ]
                    assert int(r["mask"]) == sum(y << j for j, y in enumerate(table))
                    unseen = [
                        batch[j][1 + table[j]]
                        for batch in unit[env]["test"]
                        for j in range(16)
                        if x != j
                    ]
                    assert len(unseen) == 240 and isclose(
                        mean(unseen), float(r["unseen"])
                    )
                    tables.append(table)
                assert tables[0][x] == tables[1][x] == tables[2][x]
                assert sum(a != b for a, b in zip(*tables[:2])) == 8
                assert [sum(t) for t in tables[:2]] == [8, 8]
                assert sum(a and b for a, b in zip(*tables[:2])) == 4
        kept = [
            r
            for r in saved
            if int(r["wave"]) == wave
            and r["history"] == "paired"
            and r["k"] == "1"
            and r["method"] in ("fixed", "other", "fresh")
        ]
        assert len(kept) == len({(r["world"], r["method"]) for r in kept}) == 6
        for r in kept:
            assert isclose(
                float(r["unseen"]),
                mean(
                    float(scores[j, r["world"], r["method"]]["unseen"])
                    for j in range(128)
                ),
            )
        for env in ("kept", "changed"):
            means = {r["method"]: float(r["unseen"]) for r in kept if r["world"] == env}
            (effect,) = [
                r
                for r in effects
                if int(r["wave"]) == wave
                and r["world"] == env
                and r["history"] == "paired"
                and r["k"] == "1"
                and r["reference"] == "other"
                and r["candidate"] == "fixed"
                and r["metric"] == "unseen"
            ]
            assert isclose(float(effect["saving"]), means["other"] - means["fixed"])
            print(
                f"{wave} {env}: I {means['fixed']:.2f}, II {means['other']:.2f}, uniform {means['fresh']:.2f}, II minus I {means['other'] - means['fixed']:+.2f}"
            )
        print(
            wave,
            "all retained records, masks, 240 untried evaluations and averages checked for 128 blocks",
        )
    blocks = read(P / "predict_blocks.csv")
    assert len(blocks) == 10000
    predicted = read(P / "predict.csv")
    assert len(predicted) == 5 and {int(r["moved"]) for r in predicted} == {
        0,
        2,
        4,
        6,
        8,
    }
    assert len({(r["block"], r["moved"]) for r in blocks}) == 10000
    for row in predicted:
        m = int(row["moved"])
        matching = [r for r in blocks if int(r["moved"]) == m]
        assert {int(r["block"]) for r in matching} == set(range(2000))
        assert all(
            isclose(
                float(r["mean"]),
                (float(r["minus"]) + float(r["plus"])) / 2,
                abs_tol=1.1e-8,
            )
            for r in matching
        )
        assert isclose(
            float(row["observed"]),
            mean(float(x["mean"]) for x in matching),
            abs_tol=1e-8,
        )
        assert float(row["lo"]) < float(row["predicted"]) < float(row["hi"])
        assert (float(row["observed"]) > 0) == (m <= 2)
    print(
        "Five predicted means within their simulation intervals, sign change between 2 and 4 inputs."
    )


if __name__ == "__main__":
    main(arguments(__doc__, data="B").data)
