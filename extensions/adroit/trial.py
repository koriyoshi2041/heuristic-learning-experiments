"""Run the official Gymnasium interface. No solver or model state access."""

import numpy as np
import gymnasium as gym
import gymnasium_robotics

gym.register_envs(gymnasium_robotics)


def make(name):
    return gym.make("AdroitHand" + name + "-v2")


def run(env, pi, seed, trace=0, steps=200):
    o, _ = env.reset(seed=seed)
    history = [o]
    success = []
    rewards = []
    for t in range(steps):
        a = np.asarray(pi(o, t), dtype=np.float32).clip(-1, 1)
        if trace and t % trace == 0:
            if env.spec.id == "AdroitHandDoor-v2":
                print(
                    t,
                    "latch, angle, palm, handle",
                    o[27:35].round(3),
                    "controls",
                    a[:6].round(2),
                )
            elif len(o) == 46:
                print(
                    t,
                    "palm, hammer, rot, nail",
                    o[-13:-1].round(3),
                    "controls",
                    a[:4].round(2),
                )
            else:
                print(t, o[-9:].round(3), "controls", a[:8].round(2))
        o, r, done, tr, info = env.step(a)
        history.append(o)
        rewards.append(r)
        success.append(info["success"])
        if done or tr:
            break
    return np.array(history), np.array(rewards), np.array(success)
