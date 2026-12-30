import numpy as np
import selection as c

CASES = [
    (label, m) for label in ("pyramid", "ellipse") for m in (0.080, 0.087, 0.092, 0.099)
]
CAL = range(100000, 100096)
TEST = range(101000, 101048)


def learn(rows):
    # Fit on the *previous* calibration pool. No target test returns or target IDs.

    models = []
    for label, mu in [
        (cone, u)
        for cone in ["pyramid", "ellipse"]
        for u in [0.076, 0.085, 0.094, 0.101]
    ]:
        x = np.array(
            [
                [
                    [float(r[k]) for k in ("err", "mu_l1", "mu_hat")]
                    for r in rows
                    if r["cone"] == label and float(r["mu"]) == mu and r["v"] == v
                ]
                for v in c.CANDIDATES
            ]
        )
        assert x.shape == (4, 16, 3)
        means = np.nanmean(x, axis=1)
        sd = np.maximum(np.nanstd(x, axis=1), [0.010, 0.002, 0.002])
        best = int(np.argmin(means[:, 0]))
        models.append((means, sd, best))
    return models


def likelihood(rows, models, dim):
    # Equal prior per historical condition, marginalize conditions voting for a candidate.
    x = np.array(
        [
            [rows[v][0][k] for k in ("err", "mu_l1", "mu_hat")][:dim]
            for v in c.CANDIDATES
        ]
    )
    logp = []
    who = []
    for m, s, b in models:
        y = (x - m[:, :dim]) / s[:, :dim]
        logp.append(-np.nansum(0.5 * y**2 + np.log(s[:, :dim])))
        who.append(b)
    votes = np.bincount(who, weights=np.exp(np.asarray(logp) - max(logp)), minlength=4)
    return int(votes.argmax())


def choose(ts, models):
    direct = c.direct({k: ts[k] for k in c.CANDIDATES}, 1)
    active = c.probe({k: ts[k] for k in c.PROBES}, 1)
    return dict(
        **direct,
        probe=active,
        history_error=likelihood(ts, models, 1),
        history_motion=likelihood(ts, models, 3),
    )


def select(rr, reference):
    model = learn(reference)
    out = []
    for label, mu in CASES:
        for p in range(len(CAL) // 4):
            ts = {}
            for j, v in enumerate(c.CANDIDATES + c.PROBES):
                rs = [
                    r
                    for r in rr
                    if r["cone"] == label
                    and float(r["mu"]) == mu
                    and r["v"] == v
                    and int(r["seed"]) == CAL[4 * p + j % 4]
                ]
                assert len(rs) == 1
                ts[v] = [
                    {
                        k: float(r[k])
                        for k in ("err", "mu_l1", "mu_hat", "reward", "end")
                    }
                    for r in rs
                ]
            out.append(dict(cone=label, mu=mu, panel=p, **choose(ts, model)))
    return out
