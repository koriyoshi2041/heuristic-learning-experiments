import numpy as np

if __package__:
    from .door import finger
else:
    from door import finger


class Relocate:
    def __init__(self, mode="steady"):
        self.mode = mode

    def __call__(self, o, t):
        if t == 0:
            self.prev = o[-6:-3]
            self.phase = 0
        vx, vy, vz = (o[-6:-3] - self.prev) * 100
        self.prev = o[-6:-3]
        # Offset is measured at the palm grasp site, in world coordinates.
        diff = o[-9:-6]
        offset = 0.0 if self.mode == "center" else 0.018
        if self.phase == 0 and (
            np.linalg.norm(diff[:2] + [0, offset]) < 0.018 or t >= 80
        ):
            self.phase = 1
            self.start = t
        delay = t - getattr(self, "start", 0)
        if self.phase and delay >= 50:
            ex, ey, ez = -o[-3:]
            use_arm = True
        else:
            ex, ey, ez = -diff + [0, -offset, -0.018 if self.phase else 0.10]
            use_arm = False
        hand = finger([-0.5, -0.45, -0.3], [0.6, 0, 0, 0, 0.2])
        if self.phase and delay >= 23:
            hand = finger([1, 1, 1], [1, 1, 0.5, -0.6, -1])
        # A sustained full squeeze drives the sphere back toward the wrist.
        if self.phase and delay >= 52 and self.mode == "steady":
            hand = finger([0.65, 0.65, 0.7], [1, 1, 0.5, -0.6, -1])
        x, y, z = o[:3]
        ax = (
            (-0.035 + 0.4 * o[3] - 0.9 * ez + 0.05 * vz)
            if use_arm
            else -0.034 + 0.4 * o[3] - 0.85 * ez + 0.045 * vz
        )
        arm = [
            (0.4 * x - 2 * ex + 0.21 * vx) / 0.25,
            (0.4 * y + 0.003 + 1.5 * ez - 0.14 * vz) / 0.1,
            (0.4 * z - 0.1 + 2 * ey - 0.21 * vy) / 0.4,
            ax / 0.75,
            0,
            0,
            0.5,
            0.12,
        ]
        return [*arm, *hand]
