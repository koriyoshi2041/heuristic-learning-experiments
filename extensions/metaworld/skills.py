"""State-feedback policies for the unmodified Meta-World v3 tasks."""

import numpy as np
from numpy.linalg import norm
from metaworld import policies


class Skill:
    """v1 for shelf, wall and stick-push. v3 for box. v5 for stick-pull.

    The two stick policies start with the released expert and switch to
    observed tool/object feedback. Other tasks start directly in our policy.
    """

    def __init__(self, task, v):
        self.task, self.v = task, v
        self.teacher = getattr(
            policies, "Sawyer" + task.title().replace("-", "") + "V3Policy"
        )()
        self.phase = "approach"
        self.i = self.t = 0

    def go(self, d, grip=0.7, p=16, phase="carry", damp=2.3):
        self.phase = phase
        a = np.clip(p * (np.array(d) - damp * self.vel), -1, 1)
        return np.array([*a, grip], np.float32)

    def get_action(self, o):
        h, b, c, g = o[:3], o[4:7], o[11:14], o[-3:]
        self.vel = h - o[18:21]
        self.t += 1
        # In stick-push c is the cup centre. In stick-pull it is the opening.
        if self.task == "stick-push":
            if c[0] >= g[0] - 0.045 or self.i:
                if not self.i:
                    self.hold = h.copy()
                    self.i = 1
                return self.go(self.hold - h + [-0.023, 0, 0.015], phase="brake")
        elif self.task == "stick-pull":
            if c[0] > 0.39 and b[0] >= c[0] - 0.039 or self.i:
                self.i = 1
                if self.v >= 2:
                    x = (
                        np.clip(g[0], 0.376, 0.411)
                        if self.v >= 3
                        else np.clip(g[0], 0.363, 0.409)
                    )
                    if self.v >= 4:
                        x = np.clip(g[0], 0.392, 0.406)
                        if g[0] > 0.439:
                            x = 0.429
                    if self.v >= 5:
                        x = np.clip(g[0] + 0.006, 0.382, 0.412)
                        if g[0] > 0.439:
                            x = 0.427
                    return self.go(
                        [
                            x
                            - (0.016 if self.v >= 3 else 0.021)
                            - b[0]
                            + 0.6 * (x - c[0]),
                            g[1] - 0.015 - b[1] + 0.45 * (g[1] - c[1]),
                            0.132 - b[2],
                        ],
                        phase="pull",
                    )
                return self.go(
                    [c[0] - 0.027 - b[0], g[1] - 0.014 - b[1], 0.128 - b[2]],
                    phase="pull",
                )
        elif self.task == "box-close":
            if self.i == 0:
                if norm((b - h)[:2]) > 0.011 or self.t < 12:
                    return self.go(
                        [
                            b[0] - h[0],
                            b[1] - h[1],
                            (0.24 if self.v >= 3 else 0.16) - h[2],
                        ],
                        -1,
                        phase="align",
                    )
                self.i = 1
            if self.i == 1:
                if h[2] - b[2] > 0.088:
                    return self.go(b - h + [0, 0, 0.068], -1, phase="descend")
                self.i = 2
                self.t = 0
            if self.i == 2:
                if self.t < 12:
                    return self.go(b - h + [0, 0, 0.079], 1, phase="grip")
                self.i = 3
            if self.i == 3:
                if b[2] < 0.122:
                    return self.go([0, 0, 0.15 - b[2]], 1, phase="lift")
                self.i = 4
            if self.i == 4:
                if norm((b - g)[:2]) > 0.007:
                    return self.go(g - b + [0, 0, 0.013], 1, phase="carry")
                self.i = 5
                self.t = 0
            if self.t < 24:
                return self.go(g - b + [0, 0, -0.07], 1, phase="lower")
            return self.go(
                [0, 0, 0.08 if self.t > 36 and h[2] < 0.36 else 0], -1, phase="release"
            )
        elif self.task in ("shelf-place", "pick-place-wall"):
            shelf = self.task == "shelf-place"
            if self.i == 0:
                if norm((h - b)[:2]) > 0.015 and h[2] > 0.095:
                    return self.go(b - h + [-0.004, 0, 0.085], -1, phase="align")
                self.i = 1
            if self.i == 1:
                if h[2] - b[2] > 0.042:
                    return self.go(
                        b - h + [-0.004, 0, 0.029],
                        -1 if h[2] - b[2] > 0.085 else 0.8,
                        phase="descend",
                    )
                self.i = 2
                self.t = 0
            if self.i == 2:
                if self.t < 6:
                    return self.go(b - h + [-0.004, 0, 0.036], 0.8, phase="grip")
                self.i = 3
            if self.i == 3:
                z = g[2] + 0.025 if shelf else max(0.246, g[2])
                if b[2] < z - 0.012:
                    return self.go([g[0] - b[0], 0, z - b[2]], phase="lift")
                self.i = 4
            if self.i == 4:
                if (g[1] - b[1]) > 0.024:
                    return self.go(
                        g - b + [0, 0, 0.025 if shelf else max(0, 0.246 - g[2])],
                        phase="cross",
                    )
                self.i = 5
            if shelf:
                if self.i == 5:
                    if norm(g - b) > 0.027:
                        return self.go(g - b, phase="place")
                    self.i = 6
                    self.t = 0
                return self.go(
                    [0, 0, 0.08] if self.t > 9 and h[2] < 0.46 else [0, 0, 0],
                    -1,
                    phase="release",
                )
            return self.go(g - b, phase="settle")
        return self.teacher.get_action(o)
