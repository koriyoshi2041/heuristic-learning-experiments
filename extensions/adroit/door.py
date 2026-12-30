import numpy as np


def finger(curl, thumb=(-0.2, -0.9, 0, 0, 1)):
    q = [0, *curl]
    return q * 3 + [-0.8] + q + list(thumb)


class Door:
    def __init__(self, mode="feedback"):
        self.mode = mode

    def __call__(self, o, t):
        latch, angle = o[27:29]
        palm = o[29:32]
        handle = o[32:35]
        if t == 0:
            self.initial = handle.copy()
            self.last = palm
            self.phase = 0
        speed = (palm - self.last) * 100
        self.last = palm
        dest = self.initial + [-0.040, -0.010, 0.057]
        curl = [-0.6, -0.6, -0.6]
        wr = [0.5, 0]
        if self.phase == 0 and (np.linalg.norm(dest - palm) < 0.025 or t >= 60):
            self.phase = 1
            self.start = t
        if self.phase == 1:
            curl = [0.6, 0.65, 0.5]
            dest = handle + [-0.048, 0.017, -0.08]
            if latch > 1.14 or t - self.start > 48:
                self.phase = 2
                self.start = t
        if self.phase == 2:
            # slide closed fist behind the now-vertical handle
            curl = [1, 1, 1]
            dest = handle + (
                [0.16 if t - self.start < 14 else -0.01, 0.105, 0.026]
                if self.mode != "direct"
                else [-0.006, 0.052, 0.035]
            )
            if t - self.start > 28:
                self.phase = 3
                self.start = t
        if self.phase == 3:
            dest = handle + [-0.05 + 0.39 * angle, -0.29 + 0.2 * angle, 0.033]
            curl = [1, 1, 1]
        # Clear the arc before the handle rebounds against the forearm.
        if angle > 0.96 and self.mode != "hook":
            dest = np.array([0.0, -0.38, 0.19])
        ex, ey, ez = dest - palm
        vx, vy, vz = speed
        extension = np.linalg.norm(palm + [0, 0.7, -0.2]) - 0.502
        controls = np.array(
            [
                (0.4 * extension - 0.10 + 3 * ey - 0.145 * vy) / 0.4,
                (0.40 * o[0] - 0.034 - 1.65 * ez + 0.018 * vz) / 0.75,
                (0.4 * o[1] - 1.1 * ex + 0.01 * vx) / 0.75,
                -1 / 3,
            ]
        )
        return [*controls, *wr, *finger(curl)]
