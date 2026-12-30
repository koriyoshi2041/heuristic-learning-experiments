import numpy as np

CUT = 0.0905
CANDIDATES = ["old", "soft", "arc", "arcsoft"]
PROBES = ["tap", "tap2", "diag", "diag2"]


def direct(ts, n):
    end = np.array([sum(r["end"] for r in ts[v][:n]) for v in CANDIDATES])
    err = np.array([sum(r["err"] for r in ts[v][:n]) for v in CANDIDATES])
    reward = [sum(r["reward"] for r in ts[v][:n]) for v in CANDIDATES]
    # Same trajectories, see which speed statistic has smaller relative spread.
    x = np.array(
        [[r[k] for v in CANDIDATES for r in ts[v][:n]] for k in ["mu_l1", "mu_hat"]]
    )
    cv = np.nanstd(x, axis=1) / np.nanmean(x, axis=1)
    family = int(cv[1] < cv[0])
    soft = int(np.nanmedian(x[family]) < CUT)
    return dict(
        direct=int(end.argmax()),
        distance=int(err.argmin()),
        reward=int(np.argmax(reward)),
        tiebreak=int(np.where(end == end.max(), err, np.inf).argmin()),
        passive=2 * family + soft,
    )


def probe(ts, n):
    def estimate(names):
        return np.nanmedian([r["mu_hat"] for v in names for r in ts[v][:n]])

    straight = estimate(PROBES[:2])
    diag = estimate(PROBES[2:])
    return int(straight < CUT) + 2 * int(diag > 0.85 * straight)


def decide(ts):
    row = {v: j for j, v in enumerate(CANDIDATES)}
    for n in [1, 2]:
        row.update({k + str(n * 4): v for k, v in direct(ts, n).items()})
        row["probe" + str(n * 4)] = probe(ts, n)
    return row
