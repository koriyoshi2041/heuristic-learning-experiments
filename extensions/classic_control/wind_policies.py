"""Holdout round II. All controllers receive just the public observation."""

from policies import clip


def moon_v3(obs):
    x, y, vx, vy, a, w, left, right = obs
    if left or right:
        return 0
    # Reduce the maximum tilt and leave room for the side engines during descent.
    tilt = clip(0.7 * x + 0.40 * vx, 0.33)
    error = tilt - a - 0.34 * w
    target = -min(0.38, 0.045 + 0.85 * max(0, y))
    if abs(error) > 0.18 and vy > target - 0.20:
        return 1 if error > 0 else 3
    if vy < target:
        return 2
    if abs(error) > 0.012:
        return 1 if error > 0 else 3
    return 0


def moon_v4(obs):
    x, y, vx, vy, a, w, left, right = obs
    if left or right or y < -0.005:
        return 0
    h = max(0, y)
    tilt = clip(1.18 * x + 0.92 * vx, 0.36)
    diff = tilt - a - 0.25 * w
    target = -min(0.42, 0.06 + 0.62 * h)
    if abs(diff) > 0.125 and vy > target - min(0.3, 0.6 * h):
        return 1 if diff > 0 else 3
    if vy < target:
        return 2
    if abs(diff) > 0.013:
        return 1 if diff > 0 else 3
    return 0


def moon_v5(obs):
    x, y, vx, vy, a, w, left, right = obs
    if left or right or y < -0.006:
        return 0
    h = max(0, y)
    tilt = clip(0.87 * x + 0.55 * vx, min(0.335, 0.13 + 1.1 * h))
    diff = tilt - a - 0.31 * w
    target = -min(0.34, 0.075 + 0.46 * h)
    if abs(diff) > 0.15 and vy > target - min(0.24, 0.5 * h):
        return 1 if diff > 0 else 3
    if vy < target:
        return 2
    if abs(diff) > 0.016:
        return 1 if diff > 0 else 3
    return 0


FINAL = "moon_v5"
