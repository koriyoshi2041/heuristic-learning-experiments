"""Audit choice, score the two-stage trial and vary persistence after the fact."""

import csv, json
from pathlib import Path
import numpy as np


def load(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def compare(folder):
    c = load(folder / "calibration.csv")
    t = load(folder / "test.csv")
    m = load(folder / "menu.csv")
    assert (len(c), len(t), len(m)) == (512, 2560, 1024)
    M = np.array([float(x["gap"]) for x in m]).reshape(128, 8)
    methods = ["random", "disagree"]
    policies = ["early", "late", "mean", "clean_early", "clean_late"]
    C = np.full((128, 2, 2), -1)
    T = np.full((256, 2, 5), -1)
    for x in c:
        k = int(x["panel"])
        j = methods.index(x["method"])
        w = int(x["world"])
        f = m[k * 8 + (M[k].argmax() if j else 0)]
        assert all(x[z] == f[z] for z in ["a", "b", "seed_a"])
        assert abs(float(x["action"]) - (0.184 - float(x["a"])) / 0.325) < 1e-6
        C[k, w, j] = int(x["success"])
    for x in t:
        i = int(x["pair"])
        w = int(x["world"])
        l = policies.index(x["policy"])
        assert int(x["seed_a"]) == 951000 + i * 2
        a, b = map(float, [x["a"], x["b"]])
        h = [a, b, (a + b) / 2, (a, b)[w], (a, b)[w]][l]
        assert abs(float(x["action"]) - (0.184 - h) / 0.325) < 1e-6
        T[i, w, l] = int(x["success"])
    assert np.min(T) >= 0 and np.min(C) >= 0

    def evaluate(P, H, p=1.0):
        pick = P * p + (1 - p) * P[..., ::-1, :]
        return (pick * H[..., 0:1] + (1 - pick) * H[..., 1:2]).mean(axis=-2)

    ce = C.mean(0)
    te = T.mean(0)
    correct = np.stack([C[:, 0, :], 1 - C[:, 1, :]], 1)
    paired = correct.mean(axis=1)
    rng = np.random.default_rng(20261229)
    A = rng.multinomial(128, [1 / 128] * 128, 20000) / 128.0
    B = rng.multinomial(256, [1 / 256] * 256, 20000) / 256.0
    scores = evaluate(
        (A @ C.reshape(128, 4)).reshape(-1, 2, 2),
        (B @ T.reshape(256, 10)).reshape(-1, 2, 5),
    )

    def ci(x):
        return np.quantile(x, [0.025, 0.975]).tolist()

    delta = evaluate(ce, te)
    prob = ce.mean(0)
    res = {
        "methods": methods,
        "policies": policies,
        "calibration_success_by_world": C.sum(0).tolist(),
        "correct_by_world": correct.sum(0).tolist(),
        "identification": paired.mean(0).tolist(),
        "id_gain_ci": ci(A @ (paired[:, 1] - paired[:, 0])),
        "id_pair_counts": [
            int(((paired[:, 1] - paired[:, 0]) * 2 == i).sum()) for i in (1, 0, -1)
        ],
        "test_success_by_world": T.sum(0).tolist(),
        "fixed_means": te.mean(0).tolist(),
        "test_score": delta.tolist(),
        "gain": float(delta[1] - delta[0]),
        "gain_ci": ci(scores[:, 1] - scores[:, 0]),
        "test_ci": [ci(scores[:, i]) for i in range(2)],
        "one_probe_success": prob.tolist(),
        "posthoc_stability": {
            str(p): evaluate(ce, te, p).tolist() for p in [0, 0.25, 0.5, 0.75, 1.0]
        },
        "posthoc_equal_cost_break_even": float(
            (prob[0] - prob[1]) / (delta[1] - delta[0])
        ),
        "posthoc_passive_switch": {},
    }
    for n in [1, 2, 3, 5, 10, 20]:
        z = sum(
            0.5
            * (te[w, 0] ** i * (1 - te[w, 0]) + (1 - te[w, 0] ** i) * (1 - te[w, 1]))
            for i in range(n + 1)
            for w in [0, 1]
        )
        res["posthoc_passive_switch"][n] = {
            "after_random": float(1 - prob[0] + n * (1 - delta[0])),
            "after_disagree": float(1 - prob[1] + n * (1 - delta[1])),
            "on_failure_for_n_plus_1": float(z),
        }
    return res


if __name__ == "__main__":
    result = compare(Path(__file__).resolve().parent)
    assert np.sum(result["calibration_success_by_world"], axis=0).tolist() == [177, 131]
    assert np.sum(result["correct_by_world"], axis=0).tolist() == [207, 253]
    assert np.round(100 * np.array(result["test_score"]), 2).tolist() == [88.41, 99.29]
    print(json.dumps(result, indent=2))
