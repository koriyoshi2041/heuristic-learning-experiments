import math
import numpy as np


def outcomes(M, arms, reps, pri):
    # shape n_envs x n_seeds x n_methods
    E, N, A = M.shape
    tests = arms * reps
    k = len(tests)
    L = 3**k
    rank = [a for a in pri if a in arms]
    pid = [arms.index(a) for a in rank]
    # Ternary digit per trial slot: not filled, failed, passed.
    tabs = np.arange(L)
    digits = tabs[:, None] // (3 ** np.arange(k)) % 3
    full = np.nonzero((digits != 0).all(axis=1))[0]
    assignment = (digits[full] - 1).reshape(-1, reps, len(arms)).sum(axis=1)
    take = np.asarray(rank)[np.argmax(assignment[:, pid], axis=1)]
    groups = []
    for pos, arm in enumerate(tests):
        src = np.where(digits[:, pos] == 0)[0]
        groups.append((src, src + 3**pos, src + 2 * 3**pos, arm))
    # count for the N possible withheld work seeds of one environment
    results = []
    for v in M:
        dp = np.zeros((L, N), dtype=np.int64)
        dp[0] = 1
        for s in range(N):
            prev = dp.copy()
            for src, neg, pos, arm in groups:
                dp[pos if v[s, arm] else neg] += prev[src]
            dp[:, s] = prev[:, s]  # s cannot be both trial and work
        counts = dp[full]
        tot = math.perm(N - 1, k)
        assert (counts.sum(0) == tot).all()
        trial = np.sum(counts.sum(axis=1) * assignment.sum(axis=1)) / (tot * N)
        correct = (counts * v[:, take].T).sum(0) / tot
        result = {
            "late": correct.mean(),
            "trial_wins": trial,
            "all": (trial + correct.sum() * (N - k) / N) / N,
        }
        for a in range(A):
            result["p" + str(a)] = counts[take == a].sum() / (tot * N)
        results.append(result)
    return results
