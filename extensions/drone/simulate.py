"""Run one of the archived Level 2 configurations with an external LSY installation."""

import argparse
import csv
import hashlib
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium.wrappers.jax_to_numpy import JaxToNumpy
from lsy_drone_racing import __file__ as lsy_package
from lsy_drone_racing.control.attitude_controller import AttitudeController
from lsy_drone_racing.utils import load_config

from manual import Pilot as Manual
from racer import Pilot as Racer


def build(obs, info, cfg, method, panel):
    if method == "pid_original":
        return AttitudeController(obs, info, cfg)
    if method.startswith("ppo_"):
        ckpt = Path(lsy_package).parent / "control" / "ppo_drone_racing.ckpt"
        if (
            hashlib.sha256(ckpt.read_bytes()).hexdigest()
            != "0b2b5a02fa5acfefa3f02a415b63db367ffb5720db624999a3b482503a919272"
        ):
            raise ValueError("Expected the pinned LSY checkpoint.")
        from pilots import Frozen, Waypoints

        if method == "ppo_original":
            return Frozen(obs, info, cfg)
        pilot = Waypoints(obs, info, cfg)
        pilot.live = method != "ppo_fixed"
        pilot.extend_exit = method == "ppo_exit"
        return pilot
    if method.startswith("racer_"):
        pilot = Racer(obs, info, cfg)
    else:
        pilot = Manual(obs, info, cfg)
        pilot.speed = 1.32 if panel == "paired20" else 1.0
    pilot.track = method.endswith("_live")
    return pilot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=int)
    parser.add_argument("method")
    args = parser.parse_args()
    with Path(__file__).with_name("flights.csv").open(newline="") as f:
        row = next(
            (
                r
                for r in csv.DictReader(f)
                if r["method"] == args.method and int(r["seed"]) == args.seed
            ),
            None,
        )
    if row is None:
        parser.error("Choose a seed/method combination from flights.csv")
    cfg = load_config(Path(lsy_package).resolve().parents[1] / "config" / "level2.toml")
    cfg.sim.render = False
    e = cfg.env
    e.control_mode = "attitude"
    e.sensor_range = int(row["radius_cm"]) / 100
    env = JaxToNumpy(
        gym.make(
            e.id,
            freq=e.freq,
            sim_config=cfg.sim,
            sensor_range=e.sensor_range,
            control_mode=e.control_mode,
            track=e.track,
            disturbances=e.disturbances,
            randomizations=e.randomizations,
            seed=123,
        )
    )
    try:
        obs, info = env.reset(seed=args.seed)
        pilot = build(obs, info, cfg, args.method, row["panel"])
        for step in range(1, 1501):
            action = pilot.compute_control(obs, info)
            assert action.shape == (4,) and np.isfinite(action).all()
            obs, reward, term, trunc, info = env.step(action)
            done = pilot.step_callback(action, obs, reward, term, trunc, info)
            if term or trunc or done:
                break
        print("gates crossed", int(obs["n_gates_passed"]), "steps", step)
        print("recorded gates", row["crossings"], "steps", row["steps"])
    finally:
        env.close()


if __name__ == "__main__":
    main()
