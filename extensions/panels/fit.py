"""Fit a direction ranker using labeled historical boards."""
from generate import SEEDS, materialize
import random, json
import numpy as np
from sklearn.linear_model import LogisticRegression
from operators import CODES, TERMS, arrays, coarse, evidence, fits, name


def model(evidence_rows, win_rows):
    diffs = []
    for features, wins in zip(evidence_rows, win_rows):
        for code in wins:
            gate, d = divmod(code - 1, 8)
            others = [i for i in range(8) if 1 + 8 * gate + i not in wins]
            for block in features:
                diffs.extend(block[gate, d] - block[gate, others])
    x = np.vstack(diffs)
    # Symmetric binary logistic regression of winner-minus-loser differences.
    assert x.shape[1] == len(TERMS)
    scale = x.std(0).clip(1e-6)
    design = np.vstack([x, -x]) / scale
    labels = np.repeat([1, 0], len(x))
    estimator = LogisticRegression(
        C=0.1, fit_intercept=False, max_iter=400, tol=1e-8, random_state=0
    )
    estimator.fit(design, labels)
    assert estimator.n_iter_[0] < 400
    return (estimator.coef_[0] / scale).tolist(), len(x)


def main():
    old, _, _ = materialize(0)
    features, wins = [], []
    for q in old.values():
        pairs, _ = arrays(q)
        features.append([evidence(coarse(x, y))[2] for x, y in pairs])
        winners = [j for j in CODES if fits(pairs, j)]
        assert winners
        wins.append(winners)
    ids = list(old)
    order = list(range(len(ids)))
    random.Random(SEEDS[2]).shuffle(order)
    donor = dict(zip(order, order[1:] + order[:1]))
    assert all(i != donor[i] for i in order)
    matched, n = model(features, wins)
    shuffled, m = model(features, [wins[donor[i]] for i in range(len(ids))])
    assert n == m
    print(json.dumps(dict(terms=TERMS, real=matched, shuffled=shuffled),indent=2))

if __name__ == '__main__':
    main()
