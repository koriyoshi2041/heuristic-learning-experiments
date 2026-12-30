"""Same observation, action space, dynamics and time limits for both programs."""

import argparse
import csv
from trial import make, run, np


def evaluate(name, modes, start, n, label):
    pi_cls = getattr(__import__(name.lower()), name)
    env = make(name)
    with open(label + ".csv", "x") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "task",
                "mode",
                "seed",
                "return",
                "first",
                "success_steps",
                "last",
                "over25",
                "initial",
                "final",
            ]
        )
        for mode in modes:
            summary = []
            for seed in range(start, start + n):
                h, r, s = run(env, pi_cls(mode), seed)
                assert len(s) == 200
                first = int(s.argmax()) + 1 if s.any() else -1
                ids = {
                    "Door": slice(27, 35),
                    "Hammer": slice(-13, -1),
                    "Relocate": slice(-9, None),
                }[name]
                w.writerow(
                    [
                        name,
                        mode,
                        seed,
                        float(r.sum()),
                        first,
                        s.sum(),
                        int(s[-1]),
                        int(s.sum() > 25),
                        *[",".join("%.7f" % v for v in h[i, ids]) for i in [0, -1]],
                    ]
                )
                summary.append(
                    [
                        s.any(),
                        s.sum() > 25,
                        s[-1],
                        s.sum(),
                        r.sum(),
                        first if first > 0 else np.nan,
                    ]
                )
            a = np.array(summary)
            print(
                name,
                mode,
                "n",
                n,
                "any, >25, last, success_steps, return, first",
                np.nanmean(a, axis=0).round(3),
                flush=True,
            )
            f.flush()
    env.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("task")
    p.add_argument("modes", help="comma-separated")
    p.add_argument("start", type=int)
    p.add_argument("n", type=int)
    p.add_argument("label")
    a = p.parse_args()
    evaluate(a.task, a.modes.split(","), a.start, a.n, a.label)
