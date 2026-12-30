"""Paired FetchPush evaluation over the same initial states and perturbations."""

import argparse, csv, hashlib
from pathlib import Path
import numpy as np
import mujoco
import gymnasium as gym
import gymnasium_robotics
from reserve import hand, slots, Reserve, Overlay

gym.register_envs(gymnasium_robotics)
PANEL = 191792
TEST = ["normal", "delayturn", "gainbias", "together", "skew", "reverse"]


def position(env, old, angle):
    u = env.unwrapped
    c = u.initial_gripper_xpos[:2]
    a = np.deg2rad(angle)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    q = u._utils.get_joint_qpos(u.model, u.data, "object0:joint").copy()
    q[:2] = R @ (old["achieved_goal"][:2] - c) + c
    u.goal[:2] = R @ (old["desired_goal"][:2] - c) + c
    u._utils.set_joint_qpos(u.model, u.data, "object0:joint", q)
    mujoco.mj_forward(u.model, u.data)
    o = u._get_obs()
    assert np.allclose(o["achieved_goal"][:2], q[:2])
    assert np.allclose(
        o["desired_goal"][:2] - q[:2],
        R @ (old["desired_goal"][:2] - old["achieved_goal"][:2]),
    )
    return o


def setup():
    env = gym.make("FetchPush-v4")
    assert env.unwrapped.dt == 0.04 and env.unwrapped.distance_threshold == 0.05
    apply = env.unwrapped._set_action
    captured = []

    def observe(a):
        captured.append(a.copy())
        return apply(a)

    env.unwrapped._set_action = observe
    return env, captured


def rotation(deg):
    s, c = np.sin(np.deg2rad(deg)), np.cos(np.deg2rad(deg))
    return np.array([[c, -s], [s, c]])


def scene(panel, s, c):
    rg = np.random.default_rng(panel * 1000 + s)
    spin = rg.uniform(0, 360)
    turn = rg.uniform(26.0, 46.0) * (1 if s % 2 else -1)
    speed = rg.uniform(0.54, 0.74)
    angle = rg.uniform(0, 2 * np.pi)
    bias = rg.uniform(0.13, 0.23) * np.array([np.cos(angle), np.sin(angle)])
    sign = 1 if s % 4 < 2 else -1
    delay = 1
    change = int(rg.integers(8, 18))
    active = {
        "normal": "",
        "delayturn": "DR",
        "gainbias": "GB",
        "together": "DRGB",
        "skew": "DRGB",
        "reverse": "DRGB",
    }.get(c, c)
    d = delay if "D" in active else 0
    angle = turn if "R" in active else 0.0
    gain = speed if "G" in active else 1.0
    drift = bias if "B" in active else np.zeros(2)
    mat = rotation(angle) * gain
    if c == "skew":
        mat = mat @ np.array([[1.13, 0.18 * sign], [-0.07 * sign, 0.87]])
        d = 2
    if c == "reverse":
        after = rotation(-angle) * gain
    else:
        after = mat
    return spin, d, mat, drift, change, after


def trial(sim, job):
    panel, s, j, c, tag, mask, coeff = job
    seed = panel * 10000 + s * 100 + j
    spin, d, M, b, t0, N = scene(panel, s, c)
    env, captured = sim
    o, _ = env.reset(seed=seed)
    o = position(env, o, spin)
    signature = hashlib.sha256(
        o["observation"].tobytes() + o["desired_goal"].tobytes()
    ).hexdigest()[:20]
    captured.clear()
    if mask < 0:
        ctl = Overlay("full", seed, 3.0 if tag == "free" else 0.32, 0.64)
    else:
        ctl = Reserve(mask, coeff)
    commands = np.zeros((52, 4))
    issued = commands[:50].copy()
    hits = 0
    for t in range(50):
        p = o["observation"][:6].copy()
        g = o["desired_goal"].copy()
        q = ctl.act(p, g, None) if mask < 0 else ctl(p, g)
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
    used = ctl.ticks if mask >= 0 else [None] * 4
    return dict(
        panel=panel,
        station=s,
        start=j,
        condition=c,
        method=tag,
        mask=mask,
        seed=seed,
        signature=signature,
        issued=hashlib.sha256(issued.tobytes()).hexdigest()[:20],
        steps=hits,
        end=hit,
        **dict(zip(slots, used)),
    )


def records(sim, stations):
    methods = [(f"m{i:02d}", i) for i in range(16)] + [("matrix", -1), ("free", -1)]
    for s in range(stations):
        for j in range(3):
            for c in TEST:
                signatures = set()
                issued = {}
                for tag, mask in methods:
                    row = trial(sim, (PANEL, s, j, c, tag, mask, hand))
                    signatures.add(row["signature"])
                    assert len(signatures) == 1
                    fingerprint = row["issued"]
                    group = issued.setdefault(fingerprint, len(issued))
                    yield [s, j, row["seed"], c, tag, group, row["steps"], row["end"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stations", type=int, default=32, choices=range(1, 33), metavar="N"
    )
    parser.add_argument("--out", type=Path, default=Path("results.csv"))
    args = parser.parse_args()
    sim = setup()
    try:
        with args.out.open("x", newline="") as f:
            out = csv.writer(f)
            out.writerow(
                "station start seed condition method command_group steps end".split()
            )
            out.writerows(records(sim, args.stations))
    finally:
        sim[0].close()
