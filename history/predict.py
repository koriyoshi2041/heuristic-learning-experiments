"""Compare the predicted and observed gains when inputs change groups."""

import csv
import numpy as np
from cli import arguments
from learn import idx
from run import batch


def costs(seeds):
    z = np.array([[batch(s, k)[1:] for k in [False, True]] for s in seeds])
    return z[:, :, 0] - z[:, :, 1]


def main(P):
    r = np.random.default_rng(610249037)
    neg, pos = costs(r.integers(0, 2**61, size=2048)).mean(0)
    print("calibrated savings", neg, pos, flush=True)
    data = []
    for block in range(2000):
        perm = r.permutation(idx)
        g = np.ones(16, dtype=int)
        g[perm[:8]] = -1
        raw = costs(r.integers(0, 2**61, size=16))
        u = r.random(16)
        for k in range(5):
            h = g.copy()
            h[perm[:k]] *= -1
            h[perm[8 : 8 + k]] *= -1
            res = []
            for sign in [-1, 1]:
                outcome = raw[idx, (u < 0.5 + 0.35 * h * sign).astype(int)]
                policy = outcome[0] * g[0] * g > 0
                res.append(np.mean((outcome * policy)[1:]))
            data.append([block, 2 * k, *res, np.mean(res)])
    with (P / "predict_blocks.csv").open("x") as file:
        np.savetxt(
            file,
            data,
            delimiter=",",
            header="block,moved,minus,plus,mean",
            comments="",
            fmt=["%d", "%d", "%.8f", "%.8f", "%.8f"],
        )
    values = np.array(data)[:, -1].reshape(2000, 5)
    replicates = np.stack(
        [values[r.integers(0, 2000, size=2000)].mean(0) for _ in range(4000)]
    )
    with (P / "predict.csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["moved", "relative", "predicted", "observed", "lo", "hi"])
        for k in range(5):
            ratio = ((16 - 4 * k) ** 2 - 16) / 240
            pred = (pos + neg + (pos - neg) * 0.49 * ratio) / 4
            row = [
                2 * k,
                ratio,
                pred,
                values[:, k].mean(),
                *np.percentile(replicates[:, k], [2.5, 97.5]),
            ]
            w.writerow(row)
            print(*row)


if __name__ == "__main__":
    main(arguments(__doc__, outputs=("predict_blocks.csv", "predict.csv")).out)
