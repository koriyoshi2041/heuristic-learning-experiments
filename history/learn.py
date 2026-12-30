"""Algorithms, with no access to the simulator or task identifiers."""

import numpy as np

idx = np.arange(16)
groups = np.array(
    [[1 if (m & x).bit_count() % 2 else -1 for x in idx] for m in range(1, 16)]
)
rules = np.vstack([groups, -groups])
logodds = np.log(0.85 / 0.15)


def fit(hist):
    # hist: sites by contexts by (request seed, misses A, misses B)
    signs = np.sign(hist[:, :, 1] - hist[:, :, 2])
    margin = signs @ groups.T * (0.5 * logodds)
    ll = np.logaddexp(margin, -margin)
    return int(np.argmax(np.round(np.sort(ll, axis=0).sum(0), 10)))


def predictions(order, winners, priors):
    # P(stable) = .50 + .35 E[orientation * group].
    logits = rules[:, order] * winners[None, :] * (logodds / 2)
    logits = np.column_stack((np.zeros(30), np.cumsum(logits, axis=1)))
    evidence = np.exp(logits.T)
    weights = np.tile(priors, (1, 2))[:, None, :] * evidence[None, :, :]
    posterior = weights / weights.sum(axis=2, keepdims=True)
    p = 0.5 + 0.35 * (posterior @ rules)
    return (p > 0.60000000001).astype(int), posterior


def kernel(history, order, trial):
    # Empirical covariance of B's savings. 25% diagonal shrinkage.
    gaps = history[:, :, 1] - history[:, :, 2]
    baseline = gaps.mean(0)
    cov = np.cov(gaps.T)
    full = 0.75 * cov + 0.25 * np.diag(np.diag(cov))
    diag = np.diag(np.diag(cov))
    out = []
    for matrix in (full, diag):
        deltas = trial[:, 1] - trial[:, 2] - baseline[order]
        masks = [baseline > 0]
        for k in range(1, len(order) + 1):
            j = order[:k]
            w = np.linalg.solve(matrix[np.ix_(j, j)] + np.eye(k) * 1e-6, deltas[:k])
            masks.append((baseline + matrix[:, j] @ w) > 0)
        out.append(np.array(masks, dtype=int))
    return out
