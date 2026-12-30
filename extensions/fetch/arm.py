"""Fetch policies. The only input is the dict returned by gymnasium.step/reset."""

import numpy as np
from numpy.linalg import norm


class Controller:
    def __init__(self, task, version=0, **params):
        self.task = task
        self.ver = version
        self.params = params
        self.i = self.tick = self.t = 0
        self.phase = "approach"

    def goto(self, pos, fingers=0, gain=25.0, limit=1.0, name="approach"):
        self.phase = name
        return np.array([*np.clip(gain * (pos - self.hand), -limit, limit), fingers])

    def step(self):
        self.i += 1
        self.tick = 0

    def __call__(self, obs):
        self.v = obs["observation"]
        self.hand = self.v[:3]
        self.obj = self.v[3:6]
        self.goal = obs["desired_goal"]
        self.t += 1
        self.tick += 1
        return getattr(self, self.task)(**self.params)

    def pick(self):
        h, b, g = self.hand, self.obj, self.goal
        if self.ver and self.i == 3:
            return self.goto(
                h + g - b + [0, 0, max(0, 0.452 - g[2]) * (norm((g - b)[:2]) > 0.032)],
                -1,
                name="carry",
            )
        if not self.i:
            if norm((b - h)[:2]) > 0.004:
                return self.goto(b + [0, 0, 0.09], 1)
            self.step()
        if self.i == 1:
            if norm(b - h) > 0.006 and self.tick < 7:
                return self.goto(b, 1, name="descend")
            self.step()
        if self.i == 2:
            if self.tick < (3 if self.ver else 4):
                return self.goto(b, -1, name="grip")
            self.step()
        if self.i == 3:
            if h[2] < 0.53:
                return self.goto(h + [0, 0, 0.09], -1, name="lift")
            self.step()
        return self.goto(h + g - b, -1, name="carry")

    def push(self, speed=0.35):
        h, b, g = self.hand, self.obj, self.goal
        if self.ver:
            return self.axis_push(speed)
        d = g[:2] - b[:2]
        length = norm(d)
        if length < 0.025:
            return self.goto(h + [0, 0, 0.03], name="stop")
        d = d / length
        back = np.array([*(b[:2] - d * 0.082), 0.425])
        if not self.i:
            if norm(h[:2] - back[:2]) > 0.006:
                return self.goto(back + [0, 0, 0.08])
            self.step()
        if self.i == 1:
            if h[2] > 0.435:
                return self.goto(back, name="descend")
            self.step()
        return self.goto(
            np.array([*(b[:2] - 0.027 * d), 0.425]), limit=speed, name="push"
        )

    def slide(self, speed=0.85, offset=0.065, z=0.414):
        """Align the strike to the measured distance and direction.
        All distances are metres. The action is a bounded position increment.
        """
        h, b, g = self.hand, self.obj, self.goal
        if self.ver:
            z = 0.425
            offset = 0.050
        if self.t == 1:
            d = g[:2] - b[:2]
            self.length = norm(d)
            self.dir = d / self.length
            if self.ver >= 2:
                y = abs(self.dir[1])
                # Direction-dependent travel and deflection from development episodes.
                # The contact surface is a pair of closed flat fingers, not a disk.
                xs = [
                    0,
                    0.13,
                    0.25,
                    0.34,
                    0.42,
                    0.5,
                    0.6,
                    0.68,
                    0.75,
                    0.82,
                    0.90,
                    0.97,
                    1,
                ]
                scale = np.interp(
                    y,
                    xs,
                    [
                        0.67,
                        0.665,
                        0.65,
                        0.62,
                        0.62,
                        0.695,
                        0.835,
                        0.917,
                        0.91,
                        0.84,
                        0.72,
                        0.66,
                        0.66,
                    ],
                )
                if self.ver >= 3:
                    scale -= max(0, self.length - 0.44) * np.interp(
                        y,
                        [0, 0.32, 0.37, 0.46, 0.56, 0.65, 0.8, 1],
                        [0, 0, 0, 0.13, 0.31, 0.22, 0, 0],
                    )
                turn = np.interp(
                    y,
                    xs,
                    [
                        0,
                        0,
                        0.034,
                        0.065,
                        0.02,
                        -0.02,
                        -0.041,
                        -0.044,
                        -0.017,
                        0.036,
                        0.048,
                        0.01,
                        0,
                    ],
                )
                if self.ver >= 8:
                    high = np.interp(
                        y, [0, 0.86, 0.91, 0.935, 0.965, 1], [0, 0, 1, 1, 0, 0]
                    )
                    scale -= 0.065 * high
                    turn -= 0.051 * high
                self.dir = np.array(
                    [
                        np.cos(turn) * self.dir[0] - np.sin(turn) * y,
                        np.copysign(
                            np.sin(turn) * self.dir[0] + np.cos(turn) * y, self.dir[1]
                        ),
                    ]
                )
                self.power = min(
                    np.sqrt(max(0.02, self.length - 0.012) / scale),
                    1 / max(abs(self.dir)),
                )
                if self.length > 0.64 and y < 0.36:
                    self.power = 1 / max(abs(self.dir))
            self.back = np.array([*(b[:2] - offset * self.dir), z])
        if self.ver >= 3 and self.t <= 2:
            return self.goto(h + [0, 0, 0.07], name="lift")
        if not self.i:
            if norm(h[:2] - self.back[:2]) > 0.003:
                return self.goto(self.back + [0, 0, 0.1])
            self.step()
        if self.i == 1:
            if norm(h - self.back) > 0.0015 and self.tick < 8:
                return self.goto(self.back, name="descend")
            self.step()
        if self.ver:
            speed = min(np.sqrt(self.length / 0.64), 1 / max(abs(self.dir)))
        if self.ver >= 2:
            speed = self.power
        # On near-axial long shots the Cartesian action saturates. Move the
        # puck into range, wait behind it, then remeasure its line to goal.
        if (
            self.ver >= 5
            and self.length
            > (0.665 if self.ver >= 8 else 0.634 if self.ver >= 7 else 0.663)
            and abs(self.dir[1]) < (0.448 if self.ver >= 7 else 0.435)
        ):
            bias = 0
            if self.ver >= 7:
                bias = 0.045 * np.clip((abs(self.dir[1]) - 0.2) / 0.1, 0, 1)
            if self.i == 2:
                if self.tick < 3:
                    if self.ver >= 8 and self.length > 0.76:
                        bias += 0.035
                    self.phase = "tap"
                    return np.array(
                        [
                            *(self.dir * np.sqrt((self.length - 0.575 + bias) / 0.7)),
                            0.0,
                            0.0,
                        ]
                    )
                self.step()
            if self.i == 3:
                if self.tick < 15:
                    return self.goto(
                        np.array([*(b[:2] - 0.050 * self.dir), z]), name="reset"
                    )
                delta = g[:2] - b[:2]
                self.course = delta / norm(delta)
                if self.ver >= 6:
                    self.course[1] *= 1.13 + 1.1 * bias
                    self.course /= norm(self.course)
                self.shot = min(
                    1 / self.course[0],
                    np.sqrt(
                        (
                            norm(delta)
                            + (0.031 + 0.35 * bias if self.ver >= 6 else 0.015)
                        )
                        / 0.64
                    ),
                )
                self.step()
            if self.tick < 3:
                self.phase = "strike"
                return np.array([*(self.course * self.shot), 0.0, 0.0])
            return self.goto(h + [0, 0, 0.03] if h[2] < 0.51 else h, name="coast")
        if self.ver == 4 and self.length > 0.642 and abs(self.dir[1]) < 0.43:
            if self.i == 2:
                if norm(g[:2] - b[:2]) > 0.51 and self.tick < 13:
                    self.phase = "guide"
                    return np.array([*(0.62 * self.dir), 0.0, 0.0])
                self.step()
            if self.i == 3:
                if self.tick < 4:
                    return self.goto(
                        np.array([*(b[:2] - 0.047 * self.dir), z]), name="reset"
                    )
                delta = g[:2] - b[:2]
                self.course = delta / norm(delta)
                self.shot = min(
                    1 / self.course[0], np.sqrt(max(0.02, norm(delta) - 0.01) / 0.57)
                )
                self.step()
            if self.tick < 4:
                self.phase = "strike"
                return np.array([*(self.course * self.shot), 0.0, 0.0])
            return self.goto(h + [0, 0, 0.03] if h[2] < 0.51 else h, name="coast")
        if self.ver == 3 and self.length > 0.63 and abs(self.dir[1]) < 0.44:
            if self.tick < 9:
                self.phase = "guide"
                return np.array([*(0.5 * self.dir), 0.0, 0.0])
            if self.tick == 9:
                delta = g[:2] - b[:2]
                self.course = delta / norm(delta)
                self.shot = min(
                    1 / self.course[0], np.sqrt(max(0.02, norm(delta) - 0.02) / 0.578)
                )
            if self.tick < 12:
                self.phase = "strike"
                return np.array([*(self.course * self.shot), 0.0, 0.0])
        if self.tick < (
            3
            if self.ver < 2
            else 3 + int(max(0, self.length - 0.635) / 0.03) * (abs(self.dir[1]) < 0.36)
        ):
            self.phase = "strike"
            return np.array([*(speed * self.dir), 0.0, 0.0])
        return self.goto(h + [0, 0, 0.03] if h[2] < 0.51 else h, name="coast")

    def axis_push(self, speed):
        """Approach from a face normal. Re-evaluate the long axis after braking."""
        h, b, g = self.hand, self.obj, self.goal
        d = g[:2] - b[:2]
        if norm(d) < 0.019 or self.i == 3:
            self.i = 3
            return self.goto(h + [0, 0, 0.03] if h[2] < 0.50 else h, name="stop")
        if self.i == 0:
            self.j = np.argmax(abs(d))
            if self.ver >= 2 and b[0] > 1.45 and d[0] < -0.035:
                self.j = 0
            self.sign = np.sign(d[self.j])
        j = self.j
        target = b.copy()
        target[2] = 0.426
        if self.i == 0:
            target[j] -= 0.062 * self.sign
            if h[2] < 0.491 and self.tick < 4:
                return self.goto(h + [0, 0, 0.08], name="lift")
            if norm((target - h)[:2]) > (0.009 if self.ver >= 2 else 0.004):
                return self.goto(target + [0, 0, 0.079])
            self.step()
        if self.i == 1:
            target[j] = b[j] - 0.062 * self.sign
            if h[2] > 0.435:
                return self.goto(target, name="descend")
            self.step()
        if self.i == 2:
            if d[j] * self.sign < (0.023 if self.ver >= 3 else 0.016):
                self.i = self.tick = 0
                return self.goto(h + [0, 0, 0.07], name="lift")
            target[j] = b[j] - (0.014 if self.ver >= 2 else 0.021) * self.sign
            if self.ver >= 3 and d[j] * self.sign < 0.065:
                return self.goto(target, limit=0.40, name="brake")
            return self.goto(target, limit=0.76 if self.ver >= 2 else 0.56, name="push")
