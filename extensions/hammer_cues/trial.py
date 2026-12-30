"""Run the official Gymnasium interface. No solver or model state access."""

import gymnasium as gym
import gymnasium_robotics

gym.register_envs(gymnasium_robotics)


def make(name):
    return gym.make("AdroitHand" + name + "-v2")
