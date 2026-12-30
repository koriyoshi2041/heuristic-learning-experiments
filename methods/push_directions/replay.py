"""Compare directional feedback rules under actuator disturbances."""

import argparse
import csv
import hashlib
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "push"))
from control import FIT, Predictor
from reserve import BASE, INV
from evaluate import position, setup

METHODS = [
    "base",
    "shuffle128",
    "rank1",
    "rank8",
    "rank32",
    "rank128",
    "rank512",
    "rank2048",
    "full",
    "angle",
]
CONDITIONS = ["normal", "rotate", "coupled", "change"]


def bank(method, seed):
    if method in ("base", "angle", "full"):
        return np.eye(4)
    n = int(method.replace("shuffle", "").replace("rank", ""))
    # Each matrix direction U_j V_j^T reads the current error along U,
    # weighted by how much the desired movement points along V.
    uv = np.random.default_rng(seed).uniform(0.0, 2 * np.pi, (2048, 2))[:n]
    un = np.stack((np.cos(uv), np.sin(uv)), axis=-1)
    directions = (un[:, 0, :, None] * un[:, 1, None, :]).reshape(n, 4)
    # Activations are linear so pre-summing this matrix is exact.
    out = directions
    if method.startswith("shuffle"):
        out = directions[np.random.default_rng(seed + 70398).permutation(n)]
    return out.T @ directions


class Overlay:
    def __init__(self, method, seed, cap, gain):
        self.ctrl = Predictor(BASE, replace(BASE, lead=1.0), "response")
        self.method = method
        self.bank = bank(method, seed)
        self.cap = cap
        self.gain = gain
        self.memory = np.zeros((2, 2))
        self.last = None
        self.effort = 0.0
        self.maximum = 0.0

    def act(self, p, g, trace):
        base = self.ctrl(p, g)
        a = base[:2]
        if self.last is None:
            v = np.zeros(3)
        else:
            prev, vel, ref, sent = self.last
            v = p[:3] - prev
            observed = (
                v[:2] - vel @ FIT[3:6, :2] - FIT[6, :2] - sent[2] * FIT[2, :2]
            ) @ INV
            error = ref - observed
            # All observers use the same error, ridge and forgetting factor.
            raw = np.outer(error, ref) / (ref @ ref + 0.10)
            if self.method == "angle":
                update = np.array(
                    [[0.0, raw[0, 1] - raw[1, 0]], [raw[1, 0] - raw[0, 1], 0.0]]
                )
            else:
                update = (self.bank @ raw.ravel()).reshape(2, 2)
                # Equal Frobenius length for every nonzero change, not just equal caps.
                update *= np.linalg.norm(raw) / max(np.linalg.norm(update), 1e-12)
            self.memory = 0.97 * self.memory + self.gain * update
            self.memory *= min(1.0, 0.75 / max(np.linalg.norm(self.memory), 1e-12))
        r = self.memory @ a
        r *= min(1.0, self.cap / max(np.linalg.norm(r), 1e-12))
        if self.method == "base":
            r[:] = 0
        z = base.copy()
        z[:2] = np.clip(a + r, -1.0, 1.0)
        force = float(np.linalg.norm(z[:2] - a))
        self.effort += force**2
        self.maximum = max(self.maximum, force)
        self.last = (p[:3].copy(), v, a.copy(), z)
        if trace is not None:
            trace.append([*p[:6], *g, *base[:3], *z[:3], *self.memory.ravel()])
        return z


def rotation(deg):
    s, c = np.sin(np.deg2rad(deg)), np.cos(np.deg2rad(deg))
    return np.array([[c, -s], [s, c]])


def disturb(spec, t):
    cond, theta, k = spec
    if cond == "normal":
        return np.eye(2)
    if cond == "rotate":
        return rotation(theta)
    if cond == "coupled":
        return rotation(theta * 0.72) @ np.array(
            [[1.0 - k, 0.19], [-0.05, 1.1 + k * 0.2]]
        )
    if cond == "change":
        return rotation(theta if t < 11 else -0.80 * theta)
    raise KeyError(cond)


def scene(panel, s):
    r = np.random.default_rng(panel * 1000 + s)
    spin = r.uniform(0, 360)
    theta = r.uniform(30, 54) * (1 if s % 2 == 0 else -1)
    k = r.uniform(0.1, 0.3)
    return spin, theta, k


def trial(sim, panel, s, j, cond, method, cap=0.32, gain=0.64, trace=None):
    spin, theta, k = scene(panel, s)
    seed = panel * 10000 + s * 100 + j
    env, captured = sim
    o, _ = env.reset(seed=seed)
    o = position(env, o, spin)
    state = hashlib.sha256(
        o["observation"].tobytes() + o["desired_goal"].tobytes()
    ).hexdigest()[:20]
    captured.clear()
    points = 0
    controller = Overlay(method, panel * 10000 + s * 100 + 87, cap, gain)
    for t in range(50):
        q = controller.act(o["observation"][:6].copy(), o["desired_goal"].copy(), trace)
        z = q.copy()
        z[:2] = np.clip(disturb((cond, theta, k), t) @ q[:2], -1.0, 1.0)
        o, reward, end, trunc, info = env.step(z)
        hit = int(info["is_success"])
        assert hit == int(reward + 1) and (trunc or end) == (t == 49)
        points += hit
    assert controller.maximum <= cap + 1e-10 and len(captured) == 50
    return dict(
        station=s,
        start=j,
        seed=seed,
        signature=state,
        condition=cond,
        method=method,
        steps=points,
        end=hit,
    )


def records(sim, stations):
    for s in range(stations):
        for j in range(7):
            for condition in CONDITIONS:
                for m in METHODS:
                    yield trial(sim, 177637, s, j, condition, m)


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
