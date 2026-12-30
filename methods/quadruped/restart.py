"""Paired evaluation of quadruped recovery after a motor override."""

import json, csv
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
params = json.loads((ROOT / "gait.json").read_text())


def read(name):
    return np.array(params[name])


def generate(p, n):
    # Diagonal trot. Mirror yaw about the body, allow different knee and hip paths at front and rear.
    p = np.atleast_2d(p)
    period = np.clip(p[:, 0], 6, 19)
    x = 2 * np.pi * np.arange(n)[None, :, None] / period[:, None, None] + np.array(
        [0, np.pi, 0, np.pi]
    )
    x[:, :, 2:] += p[:, 1, None, None]
    out = np.empty(x.shape + (3,))
    for i in range(3):
        for j in range(2):
            k = 2 + 9 * j + i * 3
            sl = slice(2 * j, 2 * j + 2)
            out[:, :, sl, i] = (
                p[:, k, None, None]
                + p[:, k + 1, None, None] * np.sin(x[:, :, sl])
                + p[:, k + 2, None, None] * np.cos(x[:, :, sl])
            )
    out[:, :, :, 0] *= [1, -1, -1, 1]
    return np.clip(out, [-1, -1, -0.8], [1, 1.1, 0.8]).reshape(len(p), n, 12)


def right(X):
    x = np.atleast_2d(X).reshape(-1, 4, 4, 3)
    y = np.clip(x, [-1, -1, -0.8], [1, 1.1, 0.8])
    return np.repeat(y.reshape(-1, 4, 12), [5, 7, 6, 8], axis=1)


class Dog:
    def __init__(self, p, roll, mode=1, wait=12, amplitude=1.0, ramp=7):
        self.trot = generate(p, 510)[0] * amplitude
        self.flip = right(roll)[0]
        self.mode = mode
        self.wait = wait
        self.ramp = ramp
        self.clock = 0
        self.phase = "settle"
        self.flips = 0

    def action(self, o):
        up = float(o["torso_upright"])
        if self.clock >= self.wait and self.phase == "settle":
            if up > 0.75:
                self.phase = "trot"
            elif up < -0.65 and self.mode:
                self.phase = "roll"
            elif self.clock < self.wait + 12:
                self.clock += 1
                return np.zeros(12)
            else:
                self.phase = "roll" if self.mode else "trot"
            self.clock = 0
        if self.phase == "roll" and self.clock >= len(self.flip):
            self.phase = "settle"
            self.clock = 0
            self.flips += 1
        if self.phase == "trot" and up < 0.26 and self.mode:
            self.phase = "settle"
            self.clock = 0
        t = self.clock
        self.clock += 1
        if self.phase == "roll":
            return self.flip[t]
        if self.phase == "trot":
            return self.trot[t] * min(1.0, (t + 1) / self.ramp)
        return np.zeros(12)


class Ready(Dog):
    def __init__(self, fast=1):
        super().__init__(read("race"), read("roll"), wait=12, ramp=7)
        self.fast = fast

    def action(self, o):
        up = float(o["torso_upright"])
        spin = np.linalg.norm(o["imu"][3:5])
        if self.phase == "settle":
            self.wait = 29
            if up > 0.88 and spin < 1.9:
                self.wait = 3
            if up < -0.91 and spin < 1.9:
                self.wait = 4
            if up > 0.96 and spin < 1:
                self.wait = 1
        a = super().action(o)
        if self.phase == "trot" and self.fast == 2:
            a = a * 0.65
        return a


def dmc(task, seed, agent, hold=2):
    from dm_control import suite

    e = suite.load(*task.split("_"), task_kwargs={"random": int(seed)})
    ts = e.reset()
    d = e.physics.data
    frames = []
    xaxis = int(task.startswith("walker"))
    x0 = d.qpos[xaxis]
    for t in range(1000):
        if t % hold == 0:
            a = agent.action(ts.observation)
        # Diagnostic channel. No state from this logger is passed to the policy.
        frames.append(
            [
                *d.qpos,
                *a,
                float(ts.reward or 0),
                getattr(agent, "flips", 0),
                float(ts.observation.get("torso_upright", 0)),
                *ts.observation.get("torso_velocity", np.zeros(3)),
            ]
        )
        ts = e.step(a)
        if ts.last():
            break
    frames.append(
        [
            *d.qpos,
            *a,
            ts.reward,
            getattr(agent, "flips", 0),
            float(ts.observation.get("torso_upright", 0)),
            *ts.observation.get("torso_velocity", np.zeros(3)),
        ]
    )
    F = np.array(frames)
    assert len(F) == 1001
    stat = [F[:, -6].sum(), len(F) - 1, d.qpos[xaxis] - x0]
    if task.startswith("quadruped"):
        v = F[1:, -3]
        up = F[1:, -4]
        settled = np.flatnonzero(
            np.convolve((up > 0.8) & (v > 0), np.ones(30), mode="valid") >= 28
        )
        stat += [
            F[0, -4],
            int(F[-1, -5]),
            up[-100:].mean(),
            v[-100:].mean(),
            v.sum() * 0.02,
            (settled[0] * 0.02 if len(settled) else -1),
            np.linalg.norm(np.diff(F[:, :2], axis=0), axis=1).sum(),
        ]
    else:
        stat += [getattr(agent, "calls", 0)]
    return stat, F


def faults():
    from itertools import product

    pool = []
    for left, right in product(product([-1, 1], [-1, 1.1], [-0.8, 0.8]), repeat=2):
        if left != right:
            pool.append([*left, *right, *right, *left])
    return np.array(pool)


command = faults()[30]


class Restart(Ready):
    def __init__(self, mode="ease"):
        super().__init__()
        self.kind = mode

    def action(self, o):
        up = float(o["torso_upright"])
        spin = np.linalg.norm(o["imu"][3:5])
        if self.phase == "settle":
            self.wait = 29
            if up > 0.88 and spin < 1.9:
                self.wait = 3
            if up < -0.91 and spin < 1.9:
                self.wait = 4
            if up > 0.96 and spin < 1:
                self.wait = 1
        a = Dog.action(self, o)
        if self.phase == "trot":
            if "ease" in self.kind:
                a = a * (0.65 + 0.35 * np.clip((self.clock - 15) / 25, 0, 1))
        return a


class RestartJam:
    def __init__(self, kind):
        self.q = Ready()
        self.tick = 0
        self.kind = kind

    @property
    def flips(self):
        return self.q.flips

    def action(self, o):
        t = self.tick
        self.tick += 2
        if t == 500 and self.kind != "recover":
            p = Restart(self.kind)
            p.clock, p.phase, p.flips = self.q.clock, self.q.phase, self.q.flips
            self.q = p
            if self.kind == "continue":
                self.q.mode = 0
        a = self.q.action(o)
        if 500 <= t < 540:
            return command
        return a


def trial2(s, k):
    stats, f = dmc("quadruped_run", s, RestartJam(k))
    valid = (f[541:, -4] > 0.8) & (f[541:, -3] > 1.0)
    sustained = np.flatnonzero(np.convolve(valid, np.ones(50), mode="valid") >= 46)
    return [
        *stats,
        f[500, -4],
        f[500, -3],
        f[540, -4],
        f[541:, -6].sum(),
        (sustained[0] + 1) * 0.02 if len(sustained) else -1,
    ], f


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--count", type=int, default=40, choices=range(1, 41), metavar="N"
    )
    parser.add_argument("--out", type=Path, default=Path("scores.csv"))
    args = parser.parse_args()
    seeds = json.loads((ROOT / "seeds.json").read_text())[: args.count]
    with args.out.open("x", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "seed",
                "policy",
                "return",
                "steps",
                "dx",
                "initial_up",
                "rolls",
                "end_up",
                "end_speed",
                "forward_m",
                "acquired_s",
                "path_m",
                "before_up",
                "before_speed",
                "release_up",
                "remaining_return",
                "regain_s",
            ]
        )
        for seed in seeds:
            for kind in ("continue", "recover", "ease"):
                result, _ = trial2(seed, kind)
                out.writerow([seed, kind, *result])
            f.flush()
