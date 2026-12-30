"""One restaurant, one rider, capacity three. Python standard library only."""

import argparse
import csv
import json
import random
import statistics
import math
import hashlib
from typing import NamedTuple
from itertools import permutations
from pathlib import Path
from functools import lru_cache
import policy

ROOT = Path(__file__).resolve().parent


class Ticket(NamedTuple):
    id: int
    release: int
    due: int
    x: int
    y: int


def generate(seed, mode):
    rng = random.Random(seed)
    out = []
    n = 8 if mode == "small" else rng.randint(18, 23)
    for i in range(n + (10 if mode == "peak" else 0)):
        ready = (
            rng.randrange(52 if mode == "small" else 180)
            if i < n
            else rng.randrange(55, 96)
        )
        # Manhattan distance 3–7 blocks, four delivery directions.
        r = rng.randint(3, 7)
        x = rng.randint(0, r)
        a, b = rng.choice((-1, 1)), rng.choice((-1, 1))
        out.append((ready, ready + rng.randint(19, 30), a * x, b * (r - x)))
    # Opaque IDs assigned at release, never disclose future order count.
    return [Ticket(i, *row) for i, row in enumerate(sorted(out))]


def cost(batch):
    x = y = t = 0
    times = []
    for o in batch:
        t += abs(o.x - x) + abs(o.y - y) + 1
        x, y = o.x, o.y
        times.append(t)
    return t + abs(x) + abs(y), times


def simulate(orders, fn):
    t = i = 0
    pool = []
    trips = []
    arrivals = {}
    drive = 0
    while i < len(orders) or pool:
        if not pool:
            t = max(t, orders[i].release)
        while i < len(orders) and orders[i].release <= t:
            pool.append(orders[i])
            i += 1
        route = tuple(fn(t, tuple(pool)))
        assert (
            len(route) <= 3
            and len(set(route)) == len(route)
            and set(route) <= set(pool)
        )
        if not route:
            t += 1
            if t > 1000:
                raise ValueError("Indefinite wait")
            continue
        span, eta = cost(route)
        drive += span - len(route)
        trips.append(
            dict(
                start=t,
                end=t + span,
                batch=[o.id for o in route],
                visible=[o.id for o in pool],
            )
        )
        for o, dt in zip(route, eta):
            arrivals[o.id] = t + dt
            pool.remove(o)
        t += span
    assert len(arrivals) == len(orders)
    waits = [arrivals[o.id] - o.release for o in orders]
    late = [max(0, arrivals[o.id] - o.due) for o in orders]
    results = dict(
        n=len(orders),
        ok=late.count(0),
        late=sum(late),
        worst=max(late),
        distance=round(0.3 * drive, 2),
        count=len(trips),
        finish=t,
    )
    return results, waits, dict(trips=trips, arrivals=arrivals)


def oracle(orders):
    """Offline upper bound: maximize on-time deliveries when releases are known."""

    @lru_cache(None)
    def best(mask, t):
        if not mask:
            return 0
        remaining = [
            o
            for o in orders
            if mask & (1 << o.id) and t + 1 + abs(o.x) + abs(o.y) <= o.due
        ]
        # Already hopeless orders can be delivered at the end.
        active = sum(1 << o.id for o in remaining)
        score = 0
        for q in range(1, min(3, len(remaining)) + 1):
            for route in permutations(remaining, q):
                start = max(t, max(o.release for o in route))
                span, times = cost(route)
                if any(start + dt > o.due for dt, o in zip(times, route)):
                    continue
                val = q + best(active - sum(1 << o.id for o in route), start + span)
                score = max(score, val)
                if score == len(remaining):
                    return score
        return score

    return best((1 << len(orders)) - 1, 0)


SPLITS = {
    "dev": range(101, 125),
    "test": range(3101, 3181),
    "peak": range(7101, 7181),
    "small": range(9301, 9321),
}


def stamp():
    return dict(
        files={
            f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
            for f in ("policy.py", "run.py")
        },
        versions=[f.__name__ for f in policy.versions],
        final=policy.final.__name__,
        seeds={k: [v.start, v.stop - 1] for k, v in SPLITS.items()},
    )


def evaluate(mode):
    log = ROOT / "logs" / mode
    log.mkdir(parents=True, exist_ok=True)
    versions = policy.versions
    rows = []
    times = {f: [] for f in versions}
    for seed in SPLITS[mode]:
        orders = generate(seed, mode)
        replay = dict(orders=[o._asdict() for o in orders], plans={})
        optimum = oracle(orders) if mode == "small" else None
        for f in versions:
            s, waits, trace = simulate(orders, f)
            if optimum is not None:
                assert s["ok"] <= optimum
            rows.append(dict(seed=seed, policy=f.__name__, **s, oracle=optimum))
            times[f] += waits
            replay["plans"][f.__name__] = dict(**trace, **s)
        if mode == "dev" or seed == SPLITS[mode].start:
            (log / f"{seed}.json").write_text(json.dumps(replay))
    with (log / "shifts.csv").open("w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {}
    for f in versions:
        rs = [r for r in rows if r["policy"] == f.__name__]
        n = sum(r["n"] for r in rs)
        ok = sum(r["ok"] for r in rs)
        waits = sorted(times[f])
        stats = dict(
            n=n,
            ok=ok,
            pct=round(100 * ok / n, 2),
            avg_wait=round(statistics.mean(waits), 2),
            p95=waits[math.ceil(n * 0.95) - 1],
            worst=max(waits),
            mean_late=round(sum(r["late"] for r in rs) / n, 2),
            km=round(statistics.mean(r["distance"] for r in rs), 2),
            oracle=sum(r["oracle"] for r in rs) if mode == "small" else None,
        )
        print(mode, f.__name__, stats, flush=True)
        summary[f.__name__] = stats
    (log / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=[*SPLITS, "freeze"], nargs="?", default="dev")
    args = p.parse_args()
    freeze = ROOT / "freeze.json"
    if args.split == "freeze":
        with freeze.open("x") as out:
            json.dump(stamp(), out, indent=2)
    elif args.split == "dev" or json.loads(freeze.read_text()) == stamp():
        evaluate(args.split)
    else:
        raise SystemExit("Frozen runner and policy required")
