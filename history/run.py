"""Generate paired cache histories and score the policies on fresh requests."""

import csv
import gzip
import json
from cli import arguments
import numpy as np
from learn import fit, groups, idx, kernel, predictions
from workload import trace, run


def batch(seed, stable):
    keys = trace(int(seed), stable)
    a, b = run(keys, False), run(keys, True)
    assert (a > b) == stable and a != b
    return seed, a, b


def make(seeds, y):
    return np.array([batch(s, v) for s, v in zip(seeds.flat, y.flat)]).reshape(
        (*seeds.shape, 3)
    )


def groupflip(h, flips):
    q = h.copy().reshape(8, 2, 16, 3)
    q[:] = np.where(flips[:, None, :, None], q[:, ::-1, :, :], q)
    return q.reshape(h.shape)


def check(h, q):
    def ordered(x):
        return x[x[:, :, 0].argsort(axis=0), idx, :]

    assert np.array_equal(ordered(h), ordered(q))
    assert fit(q) == fit(q[::-1])


def unit(wave, i, writer, output):
    r = np.random.default_rng([wave, i])
    a, b = r.choice(15, 2, replace=False)

    def seeds(*shape):
        return r.integers(0, 2**61, size=shape)

    def old(n):
        direction = r.choice([-1, 1], (n, 1))
        return r.random((n, 16)) < 0.5 + 0.35 * groups[a] * direction

    y = old(8)
    h = make(seeds(16, 16), np.stack((y, ~y), axis=1).reshape(16, 16))
    q = groupflip(h, np.tile(groups[a] != groups[b], (8, 1)))
    shuf = groupflip(h, r.random((8, 16)) < 0.5)
    check(h, q)
    check(h, shuf)
    assert np.all((h[:, :, 1] > h[:, :, 2]).sum(0) == 8)
    natural = make(seeds(16, 16), old(16))
    ns = natural[r.random((16, 16)).argsort(axis=0), idx, :]
    check(natural, ns)
    order = r.permutation(16)[:12]
    direction = r.choice([-1, 1])
    u = r.random(16)
    train_seed = seeds(16)
    ev = r.random((16, 16))
    test_seed = seeds(16, 16)
    assert (
        len(
            np.unique(
                np.concatenate(
                    [
                        h[:, :, 0].ravel(),
                        natural[:, :, 0].ravel(),
                        train_seed,
                        test_seed.ravel(),
                    ]
                )
            )
        )
        == 784
    )
    both = np.stack((make(test_seed, ev < 0), make(test_seed, ev < 1)))
    data = dict(
        wave=wave,
        block=i,
        source=int(a + 1),
        shift=int(b + 1),
        direction=int(direction),
        order=order.tolist(),
        old=h.tolist(),
        other=q.tolist(),
        random=shuf.tolist(),
        natural=natural.tolist(),
        shuffled_natural=ns.tolist(),
    )
    for env, g in [("kept", a), ("changed", b)]:
        pr = 0.5 + 0.35 * groups[g] * direction
        trial = make(train_seed, u < pr)[order]
        test = np.where((ev < pr)[..., None], both[1], both[0])
        cost = test[:, :, 1:].mean(0)
        data[env] = dict(observations=trial.tolist(), test=test.tolist())
        for mode, archive, randomized in [
            ("paired", h, shuf),
            ("natural", natural, ns),
        ]:
            learned, noise = map(fit, [archive, randomized])
            one = np.eye(15)
            priors = dict(
                fixed=one[learned],
                random=one[noise],
                fresh=np.full(15, 1 / 15),
                revise=one[learned] * 0.75 + (1 - one[learned]) * (0.25 / 14),
            )
            if mode == "paired":
                priors["other"] = one[fit(q)]
            decisions, post = predictions(
                order,
                np.sign(trial[:, 1] - trial[:, 2]),
                np.array(list(priors.values())),
            )
            assert not decisions[:, 0, :].any()
            masks = dict(zip(priors, decisions))
            masks["shrink"], masks["diagonal"] = kernel(archive, order, trial)
            masks["shrink_rand"] = kernel(randomized, order, trial)[0]
            assert (masks["shrink"][0] == masks["shrink_rand"][0]).all()
            masks["prior_mean"] = np.tile(masks["diagonal"][0], (13, 1))
            masks["always_a"] = np.zeros((13, 16), dtype=int)
            if mode == "paired":
                assert not masks["prior_mean"][0].any()
            meter = np.r_[0, (trial[:, 1] + trial[:, 2]).cumsum()]
            for name, m in masks.items():
                losses = cost[idx, m]
                allcost = losses.mean(1)
                for k in range(13):
                    new = losses[k].copy()
                    new[order[:k]] = 0
                    writer.writerow(
                        [
                            wave,
                            i,
                            env,
                            mode,
                            name,
                            k,
                            a + 1,
                            b + 1,
                            learned + 1,
                            noise + 1,
                            fit(q) + 1 if mode == "paired" else "",
                            float(new.sum() / (16 - k)),
                            allcost[k],
                            meter[k],
                            meter[k] + 16 * allcost[k],
                            int(m[k] @ (1 << idx)),
                            int(np.sum(m[k] != m[max(k - 1, 0)])),
                            post[3, k, [learned, learned + 15]].sum(),
                        ]
                    )
    output.write(json.dumps(data, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    files = [
        f"{seed}.{suffix}.gz"
        for seed in (433612, 904522)
        for suffix in ("csv", "jsonl")
    ]
    P = arguments(__doc__, outputs=files).out
    for wave in [433612, 904522]:
        with (
            gzip.open(P / f"{wave}.csv.gz", "xt") as f,
            gzip.open(P / f"{wave}.jsonl.gz", "xt") as o,
        ):
            w = csv.writer(f)
            w.writerow(
                "wave block world history method k true alt learned noise other unseen all paid total16 mask changes belief".split()
            )
            for i in range(128):
                unit(wave, i, w, o)
            print("done", wave, flush=True)
