"""Centralized control from the four agents' own VMAS observation vectors."""

from itertools import permutations
import numpy as np

PERMS = np.array(list(permutations(range(4))))
# Contact centres in the quadrant where goal is upper right.
LANES = {
    0: [],
    1: [0.01],
    2: [-0.025, 0.04],
    3: [-0.055, 0.005, 0.065],
    4: [-0.03, 0.03, -0.03, 0.03],
}


def slots(k):
    return [(-0.099 if j < 2 or k < 4 else -0.153, t) for j, t in enumerate(LANES[k])]


PLANS = np.array(
    [slots(k) + [(y, x) for x, y in slots(4 - k)] for k in range(5)], np.float32
)
IS_X = np.arange(4)[None, :] < np.arange(5)[:, None]


class Team:
    def __init__(self, mode):
        self.mode = mode

    def act(self, obs, t):
        delta = -obs[:, 0, 4:6]
        pos = -obs[:, :, 6:8]
        vel = obs[:, :, 2:4] - obs[:, :, 8:10]
        if self.mode == "direct":
            direction = delta / np.maximum(
                0.001, np.linalg.norm(delta, axis=-1, keepdims=True)
            )
            return np.clip(30 * (-0.06 * direction[:, None] - pos) - 7 * vel, -1, 1)
        if t % 50 == 0:
            # Estimate the fraction of the work needed on each axis.
            work = np.maximum(0, abs(delta) - 0.166)
            k = np.rint(4 * work[:, 0] / np.maximum(0.001, work.sum(-1))).astype(int)
            self.sign = np.where(delta[:, None, :] < 0, -1.0, 1.0)
            goals = PLANS[k]
            costs = ((pos[:, None] * self.sign[:, None] - goals[:, PERMS]) ** 2).sum(
                (-1, -2)
            )
            which = PERMS[costs.argmin(1)]
            self.slot = goals[np.arange(len(k))[:, None], which]
            self.axis = IS_X[k[:, None], which]
        # Work in local coordinates. First component is push direction.
        flip = self.axis[:, :, None]

        def turn(v):
            return np.where(flip, v, v[:, :, ::-1])

        p = turn(pos * self.sign)
        v = turn(vel * self.sign)
        s = turn(self.slot)
        x, y = p[:, :, 0], p[:, :, 1]
        lane = s[:, :, 1]
        target = s.copy()
        target[:, :, 0] += 0.05
        if self.mode in ("route", "wait", "hold"):
            # Go around the nearer corner before applying forward force.
            wrong = x > -0.089
            side = np.where(y > 0.0, 1.0, -1.0)
            far = (x > 0.08) & (abs(y) < 0.114)
            target[:, :, 0] = np.where(
                far, 0.132, np.where(wrong, -0.128, target[:, :, 0])
            )
            target[:, :, 1] = np.where(wrong, side * 0.136, lane)
            if self.mode != "route":
                # Finish rounding the corner before accelerating toward the box.
                target[:, :, 0] = np.where(
                    (~wrong) & (abs(y) > 0.074), -0.119, target[:, :, 0]
                )
                target[:, :, 0] = np.where(
                    (x >= 0.095) & (abs(y) < 0.11), 0.143, target[:, :, 0]
                )
                if self.mode == "hold":
                    # Keep the second row square behind the first.
                    push = (~wrong) & (abs(y) <= 0.074)
                    target[:, :, 0] = np.where(push, -0.037, target[:, :, 0])
                    target[:, :, 1] = np.where(
                        push, lane + v[:, :, 1] * 0.02, target[:, :, 1]
                    )
        action = np.clip(35 * (target - p) - 6 * v, -1.0, 1.0)
        return turn(action) * self.sign
