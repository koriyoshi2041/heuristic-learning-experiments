"""Replay the illustrated shot or the full set of paired FetchSlide interventions."""

import argparse
import csv
import hashlib
from pathlib import Path

import gymnasium as gym
import gymnasium_robotics as robotics
import numpy as np

from controller import Correct, Policy, estimate

gym.register_envs(robotics)
HERE = Path(__file__).resolve().parent
METHODS = ("prior", "free", "tap0.88")
CASE = ("rD01", 181500414)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def shot(env, seed, lag, controller):
    obs, _ = env.reset(seed=seed)
    start = hashlib.sha256(
        obs["observation"].tobytes() + obs["desired_goal"].tobytes()
    ).hexdigest()[:16]
    origin = obs["achieved_goal"].copy()
    goal = obs["desired_goal"].copy()
    pos = [origin]
    phases = ["start"]
    prev = np.zeros(4)
    for _ in range(50):
        cmd = controller(obs)
        action = (1 - lag) * cmd + lag * prev
        prev = cmd.copy()
        obs, _, _, trunc, info = env.step(action)
        pos.append(obs["achieved_goal"].copy())
        phases.append(controller.phase)
    error = np.linalg.norm(pos[-1] - goal)
    assert trunc and bool(info["is_success"]) == (error < 0.05)
    strike = phases.index("strike") - 1
    remaining = np.linalg.norm(goal[:2] - pos[strike][:2])
    stats = dict(
        start=start,
        win=int(error < 0.05),
        reaim_step=strike,
        remaining_cm=100 * remaining,
        error_cm=100 * error,
    )
    line = goal[:2] - origin[:2]
    length = np.linalg.norm(line)
    u = line / length
    v = np.array([-u[1], u[0]])
    points = []
    for k, b in enumerate(pos):
        d = (b[:2] - origin[:2]) * 100
        points.append(
            dict(
                step=k,
                phase=phases[k],
                forward_cm=d @ u,
                side_cm=d @ v,
                goal_cm=length * 100,
            )
        )
    return stats, points


def check(expected, actual):
    for key, value in actual.items():
        if key.endswith("_cm"):
            np.testing.assert_allclose(
                value, float(expected[key]), rtol=0, atol=1e-7, err_msg=key
            )
        else:
            assert str(value) == expected[key], (key, value, expected[key])


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE.parents[1] / "data" / "TAP")
    parser.add_argument("--all", action="store_true", help="Replay all 89 starts.")
    opts = parser.parse_args()
    rows = read(opts.data / "shots.csv")
    refs = {(r["table"], int(r["seed"]), r["method"]): r for r in rows}
    path_rows = read(opts.data / "paths.csv")
    paths = {
        (r["table"], int(r["seed"]), r["method"], int(r["step"])): r for r in path_rows
    }
    assert len(refs) == len(rows) == 267 and len(paths) == len(path_rows) == 153
    library = read(HERE / "library.csv")
    adjust = Correct(read(HERE / "training.csv"))
    hits = dict.fromkeys(METHODS, 0)
    count = 0
    for table in read(HERE / "tables.csv"):
        name = table["name"]
        seeds = sorted(
            {s for t, s, m in refs if t == name and (opts.all or (t, s) == CASE)}
        )
        if not seeds:
            continue
        ctx = estimate(table, library)
        env = gym.make("FetchSlide-v4")
        try:
            model = env.unwrapped.model
            for k in ("table0", "object0"):
                model.geom(k).friction[0] = float(table["mu"])
            assert model.npair == 0 and env.spec.max_episode_steps == 50
            for seed in seeds:
                for method in METHODS:
                    actual, points = shot(
                        env, seed, float(table["w"]), Policy(method, ctx, adjust)
                    )
                    check(refs[name, seed, method], actual)
                    hits[method] += actual["win"]
                    if (name, seed) == CASE:
                        for point in points:
                            check(paths[name, seed, method, point["step"]], point)
                        print(
                            f"{name} {seed} {method}  remaining {actual['remaining_cm']:.2f} cm  error {actual['error_cm']:.2f} cm"
                        )
                count += 1
        finally:
            env.close()
    assert count == (89 if opts.all else 1)
    print("Verified", count, "starts and all 153 illustrated trajectory points.")
    for method in METHODS:
        print(f"{method}  {hits[method]}/{count}")


if __name__ == "__main__":
    main()
