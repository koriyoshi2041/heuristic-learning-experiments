"""Score two histories with the same one- and two-input records."""

import sys
import csv
import random
import itertools
import collections
from pathlib import Path
from statistics import mean
from receiver import signs, pairs, maximum_entropy, predict

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "history"))
import workload as sim
from cli import arguments


def save(output, file, fields, rows):
    with (output / file).open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)


def sample(seed, yes):
    sequence = sim.trace(seed, yes)
    a, b = (sim.run(sequence, k) for k in (False, True))
    assert len(sequence) == 128 and a != b and (a > b) == yes
    return (seed, a, b)


def sgn(t):
    return 1 if t[1] > t[2] else -1


def decode(p):
    return "".join("AB"[k] for k in p)


def product(d):
    return itertools.product((-1, 1), repeat=d)


def patterns(rel):
    return [(a, b, rel * a * b) for a, b in product(2)]


def historical(output):
    fixed = {
        (j, u): sample(917264000 + j * 2 + int(u == 1), u == 1)
        for j in range(3)
        for u in (-1, 1)
    }
    samples = {
        rel: tuple(tuple(fixed[j, u] for j, u in enumerate(p)) for p in patterns(rel))
        for rel in (1, -1)
    }
    save(
        output,
        "history.csv",
        "archive site context trace_seed misses_A misses_B",
        [
            [rel, i, "XYZ"[j], *v]
            for rel, records in samples.items()
            for i, r in enumerate(records)
            for j, v in enumerate(r)
        ],
    )
    for k in (1, 2):
        for js in itertools.combinations(range(3), k):
            hist = [
                collections.Counter(tuple(r[j] for j in js) for r in samples[rel])
                for rel in (1, -1)
            ]
            assert hist[0] == hist[1]
    received = {
        rel: tuple(tuple(t[1:] for t in r) for r in mat) for rel, mat in samples.items()
    }
    assert pairs(received[1]) == pairs(received[-1])
    return {
        1: signs(received[1]),
        -1: signs(received[-1]),
        "pair": maximum_entropy(pairs(received[1])),
        "none": tuple(product(3)),
    }


def exhaust(output, bank):
    out = []
    summary = collections.Counter()
    for n in range(3):
        for obs in itertools.product(itertools.product(range(3), (-1, 1)), repeat=n):
            (p, x), (q, y) = [predict(bank[z], obs) for z in (1, -1)]
            used = set(i for i, v in obs)
            changed = {i for i in range(3) if x[i] != y[i]}
            assert changed == (set(range(3)) - used if len(used) == 2 else set())
            assert {i for i in range(3) if p[i] != q[i]} == changed
            assert predict(bank["none"], obs) == predict(bank["pair"], obs)
            if len(used) < 2:
                assert predict(bank["pair"], obs) == (p, x)
            if changed:
                j = next(iter(changed))
                assert sorted((float(p[j]), float(q[j]))) == [0.3285, 0.6715]
            summary[n, bool(changed)] += 1
            out.append(
                [
                    n,
                    " ".join("XYZ"[i] + "=" + ("B" if w == 1 else "A") for i, w in obs),
                    *map(float, p),
                    *map(float, q),
                    decode(x),
                    decode(y),
                    decode(predict(bank["pair"], obs)[1]),
                ]
            )
    save(
        output,
        "all_histories.csv",
        "n observed plus_X plus_Y plus_Z minus_X minus_Y minus_Z plus_actions minus_actions pair_actions",
        out,
    )
    print("prefix sizes and action differences", summary, flush=True)


def ci(data, seed):
    rng = random.Random(seed)
    b = sorted(sum(rng.choices(data, k=len(data))) / len(data) for j in range(4000))
    return b[99], b[3899]


def execute(index, seed, output, bank, contrasts):
    rng = random.Random(seed)
    used = set()
    summaries = collections.defaultdict(list)
    savings = collections.defaultdict(lambda: collections.defaultdict(list))
    with (output / f"wave{index}.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            "block relation latent order seed_X A_X B_X seed_Y A_Y B_Y seed_Z A_Z B_Z observed1 observed2 actual3 paid4 plus minus pair".split()
        )
        for block in range(128):
            for rel in (1, -1):
                for latent in patterns(rel):
                    for order in itertools.permutations(range(3)):
                        runs = []
                        for value in latent:
                            k = rng.getrandbits(62)
                            assert k not in used and not 917264000 <= k < 917264006
                            used.add(k)
                            runs.append(sample(k, (value == 1) ^ (rng.random() < 0.15)))
                        i, j, t = order
                        obs = ((i, sgn(runs[i])), (j, sgn(runs[j])))
                        paid = sum(runs[i][1:]) + sum(runs[j][1:])
                        losses = {}
                        for stage in (0, 1, 2):
                            for tag, pool in bank.items():
                                p, v = predict(pool, obs[:stage])
                                a = v[t]
                                loss = runs[t][1 + a]
                                losses[stage, tag] = loss
                                name = (
                                    "matching"
                                    if tag == rel
                                    else "opposite"
                                    if tag == -rel
                                    else tag
                                )
                                summaries[rel, stage, name].append(
                                    (loss, int(a == (sgn(runs[t]) == 1)), int(a), paid)
                                )
                            summaries[rel, stage, "alwaysA"].append(
                                (runs[t][1], int(sgn(runs[t]) == -1), 0, paid)
                            )
                        assert losses[2, "none"] == losses[2, "pair"] == runs[t][1]
                        for tag, alt in [("matching", rel), ("opposite", -rel)]:
                            savings[tag][block].append(runs[t][1] - losses[2, alt])
                        writer.writerow(
                            [
                                block,
                                rel,
                                "".join("+" if k > 0 else "-" for k in latent),
                                "".join("XYZ"[j] for j in order),
                                *itertools.chain.from_iterable(runs),
                                obs[0][1],
                                obs[1][1],
                                sgn(runs[t]),
                                paid,
                                *[
                                    decode(predict(bank[z], obs)[1])
                                    for z in [1, -1, "pair"]
                                ],
                            ]
                        )
    final = []
    for stage in (0, 1, 2):
        for rel in (1, -1, 0):
            for name in ("matching", "opposite", "none", "pair", "alwaysA"):
                arr = sum(
                    [summaries[z, stage, name] for z in ([rel] if rel else [1, -1])], []
                )
                m, correct, useB, paid = map(mean, zip(*arr))
                final.append(
                    [
                        index,
                        stage,
                        rel,
                        name,
                        len(arr),
                        m,
                        correct,
                        useB,
                        paid if stage == 2 else "",
                        paid + m if stage == 2 else "",
                    ]
                )
                if rel == 0 and stage == 2:
                    print("cost", final[-1], flush=True)
    for name, byblock in savings.items():
        vec = list(map(mean, byblock.values()))
        delta = [index, name, mean(vec), *ci(vec, seed + 100)]
        print("delta", delta, flush=True)
        contrasts.append(delta)
    return final


def main(output):
    bank = historical(output)
    exhaust(output, bank)
    contrasts = []
    rows = execute(1, 301168913, output, bank, contrasts) + execute(
        2, 429116725, output, bank, contrasts
    )
    save(
        output,
        "summary.csv",
        "wave stage relation method n misses accuracy useB paid4 total5",
        rows,
    )
    save(output, "comparisons.csv", "wave method saved_vs_pairs lo hi", contrasts)


if __name__ == "__main__":
    files = (
        "history.csv",
        "all_histories.csv",
        "wave1.csv",
        "wave2.csv",
        "summary.csv",
        "comparisons.csv",
    )
    main(arguments(__doc__, outputs=files).out)
