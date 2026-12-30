"""Each policy receives only the current public observation, converted to Python floats."""

from math import atan2


def clip(value, limit):
    return max(-limit, min(limit, value))


def car_v0(obs):
    return 2  # The flag is to the right.


def pend_v0(obs):
    c, s, w = obs
    return clip(-10 * atan2(s, c) - 3 * w, 2)


def moon_v0(obs):
    x, y, vx, vy, a, w, left, right = obs
    if left or right:
        return 0
    return 2 if vy < -0.3 else 0


def car_v1(obs):
    x, v = obs
    return 2 if v >= 0 else 0


def pend_v1(obs):
    c, s, w = obs
    if abs(atan2(s, c)) < 0.45:
        return pend_v0(obs)
    return 2 if w >= 0 else -2


def car_v2(obs):
    x, v = obs
    return 2 if v > 0 else 0


def pend_v2(obs):
    c, s, w = obs
    a = atan2(s, c)
    if abs(a) < 0.50 and abs(w) < 2.5:
        return pend_v0(obs)
    lack = 15 * (1 - c) - 0.5 * w * w
    return clip(lack * (1 if w >= 0 else -1), 2)


def car_v3(obs):
    x, v = obs
    if v == 0:
        return 0 if x > -0.48 else 2
    return car_v1(obs)


def car_v4(obs):
    x, v = obs
    if -0.36 < x < -0.1 and 0 < v < 0.009:
        return 0
    if x < -0.97 and -0.019 < v < 0:
        return 2
    return car_v3(obs)


def land(obs, slow, straighten):
    x, y, vx, vy, a, w, left, right = obs
    if left or right:
        return 0
    # Positive tilt bends the main thrust to the left. Anticipate rotational inertia.
    h = max(y, 0)
    tilt_limit = min(0.45, h) if straighten else 0.45
    tilt = clip(x + 0.56 * vx, tilt_limit)
    diff = tilt - a - 0.45 * w
    target = -min(0.30, 0.07 + 0.55 * h) if slow else -0.30
    if vy < target:
        return 2
    if abs(diff) > 0.025:
        return 1 if diff > 0 else 3
    return 0


def moon_v1(obs):
    return land(obs, slow=False, straighten=False)


def moon_v2(obs):
    return land(obs, slow=True, straighten=True)


def moon_v2a(obs):
    return land(obs, slow=True, straighten=False)


def moon_v2b(obs):
    return land(obs, slow=False, straighten=True)


FINAL = {"car": "car_v4", "pend": "pend_v2", "moon": "moon_v2a"}
