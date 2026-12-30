"""Independent score replay for the two frozen waves. Requires only NumPy.
An input bit of 1 selects B. Work masks are hexadecimal, least significant bit
first. Holdout totals use three hex digits per A/B value for 16 fresh batches.
"""

import csv
import os
from itertools import combinations
from pathlib import Path

for key in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS",
):
    os.environ[key] = "1"
import numpy as np  # noqa: E402  (set thread limits before loading NumPy)

ROOT = Path(__file__).resolve().parent
WORLDS = ("kept", "reversed", "changed")
FIXED = "full ward safe mean cov sign unanimous permanent".split()
ONLINE = "ward safe local mean fresh cov pair4 stop4".split()


def score(row):
    seen = [int(v, 16) for v in row["order4"]]
    unseen = sorted(set(range(16)) - set(seen))
    assert len(unseen) == 12
    data = row["holdout"]
    assert len(data) == 96
    hold = [
        [int(data[6 * i + 3 * j : 6 * i + 3 * j + 3], 16) for j in range(2)]
        for i in range(16)
    ]
    raw = bytes.fromhex(row["pairs64"])
    costs = list(zip(raw[::2], raw[1::2]))
    assert len(costs) == 64
    fees = sum(sum(c) for c in costs[:4])
    assert fees == int(row["fees"])
    # Recompute the original Ward lookup from the four paired costs.
    key = int(row["key"])

    def group(i):
        return (key >> i) & 1

    for i in range(16):
        matches = [
            costs[j][0] - costs[j][1]
            for j, x in enumerate(seen)
            if group(i) == group(x)
        ]
        assert ((int(row["ward"]) >> i) & 1) == bool(matches and sum(matches) >= 0)
    result = {}
    for m in FIXED:
        mask = int(row[m])
        result[m] = sum(hold[i][(mask >> i) & 1] for i in unseen) / 192
        result["paid_" + m] = result[m] + fees / 192
    assert all(((int(row["full"]) >> i) & 1) == 0 for i in unseen)
    result["A"] = sum(hold[i][0] for i in unseen) / 192
    assert result["A"] == result["full"]
    result["fees"] = fees
    result["work_A"] = sum(c[0] for c in costs) / 64
    for m in ONLINE:
        mask = int(row["a_" + m], 16)
        acts = [(mask >> i) & 1 for i in range(64)]
        charges = [c[a] for a, c in zip(acts, costs)]
        if m == "pair4":
            result["work_pair4_no_fee"] = sum(charges) / 64
            charges[:4] = [sum(c) for c in costs[:4]]
        if m == "safe":
            limits = [int(row[k]) for k in ("thresholdA", "thresholdB")]
            sensed = [v <= limits[a] for a, v in zip(acts, charges)]
            assert sum(int(bit) << i for i, bit in enumerate(sensed)) == int(
                row["y_safe"], 16
            )
            result["error"] = (
                sum(bit != (a > b) for bit, (a, b) in zip(sensed, costs)) / 64
            )
        result["work_" + m] = sum(charges) / 64
    return result


def report(label, data, rng):
    n = len(data["A"])
    bag = rng.multinomial(n, np.full(n, 1 / n), size=4000).astype(float)
    print("\n", label, n, "history blocks. Misses per batch of 128 requests.")

    def describe(title, x):
        lo, hi = np.percentile((bag @ x) / n, [2.5, 97.5])
        print(f"{title}: {x.mean():.5f} [{lo:.5f}, {hi:.5f}]")
        return lo

    a, w, s = (data[m] for m in ["A", "ward", "safe"])
    orig = (w - a)[:, 2]
    loss = (s - a)[:, 2]
    gain = (a - w)[:, :2].mean(1)
    kept = (a - s)[:, :2].mean(1)
    describe("Changed: Ward minus A", orig)
    describe("Changed: safe minus A", loss)
    describe("Changed: Ward minus safe", orig - loss)
    describe("Retained: A minus Ward", gain)
    describe("Retained: A minus safe", kept)
    describe("Retained: Ward minus safe", kept - gain)
    print(
        "Harm removed %.4f%%; savings retained %.4f%%"
        % (100 * (orig - loss).mean() / orig.mean(), 100 * kept.mean() / gain.mean())
    )
    for label_ratio, top, bottom in [
        ("harm removed", orig - loss, orig),
        ("savings retained", kept, gain),
    ]:
        print(
            "Supplementary paired ratio interval (%)",
            label_ratio,
            np.percentile(100 * (bag @ top) / (bag @ bottom), [2.5, 97.5]),
        )
    lower1 = describe("Half-loss margin", 0.5 * orig - loss)
    lower2 = describe("75% retention margin", kept - 0.75 * gain)
    print("Both lower limits positive:", bool(lower1 > 0 and lower2 > 0))
    if label != "pooled":
        return
    assert min(lower1, lower2) > 0
    print("Kept, reversed, changed, retained average, equal three-way average")
    for k, x in data.items():
        print(k, np.round([*x.mean(0), x[:, :2].mean(), x.mean()], 5))
    for m in [
        "ward",
        "local",
        "mean",
        "pair4",
        "pair4_no_fee",
        "stop4",
        "fresh",
        "cov",
    ]:
        diff = data["work_" + m] - data["work_safe"]
        describe("64 jobs, changed: " + m + " minus safe", diff[:, 2])
        describe("64 jobs, equal: " + m + " minus safe", diff.mean(1))
    describe(
        "192 later batches plus both probe executions, A without probes minus paid safe, equal",
        (a - data["paid_safe"]).mean(1),
    )
    describe(
        "192 later batches plus both probe executions, A without probes minus paid safe, changed",
        (a - data["paid_safe"])[:, 2],
    )


def check_predictions(rows):
    """Use the archived Ward key and regenerated historical signs only.
    Explicitly enumerate all 12,870 balanced labelings, independently of
    the original polynomial recurrence. No future requests or world IDs.
    """
    candidates = np.zeros((12870, 16))
    candidates[np.arange(12870)[:, None], list(combinations(range(16), 8))] = 1

    def vector(mask):
        return ((mask >> np.arange(16)) & 1) * 2 - 1

    def affine(z):
        table = z[np.bitwise_xor.outer(np.arange(16), np.arange(16))]
        return np.all(table * z[0] == np.outer(z, z))

    for i in range(512):
        rng = np.random.default_rng([48139317 if i < 256 else 48139341, i % 256, 0])
        while True:
            base = np.full(16, -1)
            base[rng.choice(16, 8, replace=False)] = 1
            if not affine(base):
                break
        # Advance the upstream design RNG to the eight historical site draws.
        while True:
            shifted = base.copy()
            for sign in (1, -1):
                shifted[
                    rng.choice(np.flatnonzero(base == sign), 4, replace=False)
                ] *= -1
            if not affine(shifted):
                break
        rng.integers(2, size=8)
        rng.permutation(3)
        # A site's overall direction cancels in the leave-one-input-out vote.
        old = base * np.where(rng.random((8, 16)) < 0.15, -1, 1)
        agreement = old * vector(int(rows[3 * i]["key"]))
        score = (old * np.sign(agreement.sum(1, keepdims=True) - agreement)).sum(0)
        mass = (0.85 / 0.15) ** (candidates @ score)
        prior = (mass + mass[::-1]) / (2 * mass.mean())
        for row in rows[3 * i : 3 * i + 3]:
            x = [int(c, 16) for c in row["order4"]]
            a, b = np.array(list(bytes.fromhex(row["pairs64"][:16]))).reshape(4, 2).T
            evidence = (0.85 / 0.15) ** (candidates[:, x] @ np.sign(a - b))
            for method, weight in [("safe", 1 / 3), ("mean", 2 / 3), ("permanent", 1)]:
                post = evidence * (weight * prior + 1 - weight)
                p = 0.15 + 0.70 * (post @ candidates) / post.sum()
                predicted = sum(1 << j for j in np.flatnonzero(p > 0.60 + 1e-10))
                assert predicted == int(row[method]), (
                    i,
                    method,
                    p,
                    predicted,
                    row[method],
                )
    print("Enumerated balanced posterior matches all safe, mean and permanent masks.")


with (ROOT / "inputs.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 512 * 3
scores = []
for i, r in enumerate(rows):
    assert r["wave"] == ("first" if i < 768 else "second")
    assert int(r["block"]) == i // 3 % 256 and r["world"] == WORLDS[i % 3]
    assert all(
        r[k] == rows[3 * (i // 3)][k]
        for k in ("key", "order4", "thresholdA", "thresholdB")
    )
    scores.append(score(r))
check_predictions(rows)
all_data = {k: np.array([q[k] for q in scores]).reshape(512, 3) for k in scores[0]}
rng = np.random.default_rng(48139371)
for name, part in [
    ("first", slice(256)),
    ("second", slice(256, None)),
    ("pooled", slice(None)),
]:
    report(name, {k: v[part] for k, v in all_data.items()}, rng)
