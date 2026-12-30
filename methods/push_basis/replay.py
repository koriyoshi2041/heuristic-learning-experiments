"""Fit an affine correction within a fixed subspace during a single push."""

import argparse
import csv
import hashlib
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "push"))
from control import FIT, Predictor
from reserve import BASE, INV, Reserve, Overlay as MatrixOverlay, hand
from evaluate import position, setup, scene as stimulus, TEST


def calibrate():
    # Only effects of separate, known calibration interventions. No test station or action outcomes.
    examples = []
    for i in range(80):
        for c in ["G", "R", "B"]:
            spin, _, M, b, _, _ = stimulus(204771, i, c)
            examples.append(np.column_stack([M - np.eye(2), b]).ravel())
    u, s, v = np.linalg.svd(np.array(examples), full_matrices=False)
    assert s[3] > 0.5 and s[4] < 1e-9
    return s, v.reshape(6, 2, 3)


S, V = calibrate()


def random_axes(draw):
    return np.linalg.qr(np.random.default_rng(240981 + draw).normal(size=(6, 6)))[
        0
    ].reshape(6, 2, 3)


class Unified:
    def __init__(self, method):
        if method.startswith("rank"):
            self.k = int(method[4:])
            self.axes = V[: self.k]
        else:
            self.k = 4
            self.axes = random_axes(0 if method == "rand4" else int(method[-1]))[:4]
        self.ctrl = Predictor(BASE, replace(BASE, lead=1.0), "response")
        self.prev = None
        self.prev_v = np.zeros(3)
        self.sent = []
        self.G = np.zeros((self.k, self.k))
        self.h = np.zeros(self.k)
        self.T = np.zeros((2, 3))
        self.ticks = [0, 0, 0, 0]

    def __call__(self, p, g):
        base = self.ctrl(p, g)
        depth = self.ctrl.ticks
        if depth:
            self.ticks[0] += 1
        if self.prev is not None:
            v = p[:3] - self.prev
            i = len(self.sent) - 1 - depth
            if i >= 0 and self.k and self.prev[2] > 0.454:
                q = self.sent[i]
                z = (
                    v[:2] - self.prev_v @ FIT[3:6, :2] - FIT[6, :2] - q[2] * FIT[2, :2]
                ) @ INV
                # Fit the difference between issued and realized displacements in the chosen basis.
                F = (self.axes @ np.array([q[0], q[1], 1.0])).T
                self.G = 0.87 * self.G + F.T @ F
                self.h = 0.87 * self.h + F.T @ (z - q[:2])
                w = np.linalg.solve(self.G + 0.035 * np.eye(self.k), self.h)
                self.T = np.einsum("k,kij->ij", w, self.axes)
            self.prev_v = v
        M = np.eye(2) + self.T[:, :2]
        out = base.copy()
        if self.k:
            b = base[:2] - self.T[:, 2]
            # Regularized inverse, anchored on the requested action.
            z = np.linalg.solve(M.T @ M + 0.025 * np.eye(2), M.T @ b + 0.025 * base[:2])
            out[:2] = np.clip(z, -1.0, 1.0)
        self.ticks[1] += int(np.linalg.norm(out[:2] - base[:2]) > 0.01)
        self.ticks[2] += np.sum((out[:2] - base[:2]) ** 2)
        self.ticks[3] += np.sum(self.T**2)
        self.sent.append(out.copy())
        self.prev = p[:3].copy()
        return out


def trial(sim, s, j, c, tag):
    panel = 205378
    seed = panel * 10000 + s * 100 + j
    spin, d, M, b, t0, N = stimulus(panel, s, c)
    env, captured = sim
    o, _ = env.reset(seed=seed)
    o = position(env, o, spin)
    signature = hashlib.sha256(
        o["observation"].tobytes() + o["desired_goal"].tobytes()
    ).hexdigest()[:20]
    captured.clear()
    if tag == "matrix":
        ctl = MatrixOverlay("full", seed, 0.32, 0.64)
    elif tag in ("base", "hand"):
        ctl = Reserve(0 if tag == "base" else 15, hand)
    else:
        ctl = Unified(tag)
    commands = np.zeros((52, 4))
    issued = commands[:50].copy()
    hits = 0
    for t in range(50):
        p = o["observation"][:6].copy()
        g = o["desired_goal"].copy()
        q = ctl.act(p, g, None) if tag == "matrix" else ctl(p, g)
        issued[t] = q
        commands[t + d] = q
        commands[t + d, :2] = np.clip((M if t < t0 else N) @ q[:2] + b, -1.0, 1.0)
        o, reward, end, trunc, info = env.step(commands[t])
        hit = int(info["is_success"])
        hits += hit
        assert hit == int(reward + 1) and bool(end or trunc) == (t == 49)
    assert (
        np.array_equal(np.array(captured), commands[:50]) and np.max(abs(issued)) <= 1
    )
    return dict(
        station=s,
        start=j,
        condition=c,
        method=tag,
        seed=seed,
        signature=signature,
        steps=hits,
        end=hit,
    )


def records(sim, stations):
    methods = (
        ["base", "hand", "matrix", "rand4"]
        + [f"rank{i}" for i in (0, 1, 2, 3, 4, 6)]
        + [f"random{i}" for i in (1, 2, 3, 4)]
    )
    for s in range(stations):
        for j in range(3):
            for c in TEST:
                for tag in methods:
                    yield trial(sim, s, j, c, tag)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stations", type=int, choices=range(1, 29), default=1, metavar="N"
    )
    parser.add_argument("--out", type=Path, default=Path("replay.csv"))
    args = parser.parse_args()
    sim = setup()
    try:
        with args.out.open("x", newline="") as f:
            out = csv.DictWriter(
                f,
                fieldnames="station start seed signature condition method steps end".split(),
                extrasaction="ignore",
            )
            out.writeheader()
            for row in records(sim, args.stations):
                out.writerow(row)
    finally:
        sim[0].close()


if __name__ == "__main__":
    main()
