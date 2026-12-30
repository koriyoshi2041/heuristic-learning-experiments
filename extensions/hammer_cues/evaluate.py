"""Paired sensor experiment. Writes to a new directory, never to the source runs."""

import csv
import sys
from pathlib import Path
import numpy as np
from hammer import Hammer
from trial import make


def main(path):
    path.mkdir(exist_ok=False)
    env = make("Hammer")

    def height(s):
        x = env.reset(seed=int(s))[0]
        assert x.shape == (46,)
        return float(x[44])

    def pair(s):
        return (s, height(s), height(s + 1))

    def execute(s, a, b, w, mode):
        obs, _ = env.reset(seed=s + w)
        true = (a, b)[w]
        assert true == obs[44]
        p = Hammer()
        if mode.startswith("clean"):
            a = b = true
        early = None
        for t in range(200):
            # Only the reported scalar changes. The controller never sees w or the seed.
            x = obs.copy()
            x[44] = a if t < 60 else b
            if t == 0:
                early = x[44]
            if mode.endswith("early"):
                x[44] = early
            if mode == "mean" and t >= 60:
                x[44] = (early + x[44]) / 2
            act = np.asarray(p(x, t), dtype=np.float32).clip(-1, 1)
            obs, r, done, tr, info = env.step(act)
            assert np.isfinite(obs).all() and not done and (not tr or t == 199)
            if t == 60:
                first = float(act[0])
        return [first, int(info["success"])]

    with (
        (path / "menu.csv").open("w") as m,
        (path / "calibration.csv").open("w") as c,
        (path / "test.csv").open("w") as f,
    ):
        menus = csv.writer(m)
        cal = csv.writer(c)
        test = csv.writer(f)
        menus.writerow("panel index seed_a a b gap".split())
        cal.writerow("panel method seed_a a b world action success".split())
        test.writerow("pair seed_a a b world policy action success".split())
        for k in range(128):
            opts = [pair(931000 + k * 16 + 2 * j) for j in range(8)]
            for j, (s, a, b) in enumerate(opts):
                menus.writerow([k, j, s, a, b, abs(a - b)])
            for name, (s, a, b) in zip(
                ["random", "disagree"],
                [opts[0], max(opts, key=lambda x: abs(x[1] - x[2]))],
            ):
                for w in (0, 1):
                    cal.writerow([k, name, s, a, b, w, *execute(s, a, b, w, "early")])
            if (k + 1) % 32 == 0:
                c.flush()
                print("calibration", k + 1, flush=True)
        for i in range(256):
            s, a, b = pair(951000 + 2 * i)
            for w in (0, 1):
                for mode in ["early", "late", "mean", "clean_early", "clean_late"]:
                    test.writerow([i, s, a, b, w, mode, *execute(s, a, b, w, mode)])
            if (i + 1) % 32 == 0:
                f.flush()
                print("test", i + 1, flush=True)
    env.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
