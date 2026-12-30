"""Position and orientation feedback only. Metaworld 3.x observations."""

import numpy as np


def workpoint(o, peg):
    p = o[4:7]
    if peg:
        # xyzw, pegGrasp -> pegHead in the object's frame
        x, y, z, w = o[7:11]
        u = np.array([x, y, z])
        v = np.array([-0.13, 0.0, -0.01])
        return (
            p
            + (2 * w * w - 1) * v
            + 2 * u * (u @ v)
            + 2 * w * np.array([-0.01 * y, -0.13 * z + 0.01 * x, 0.13 * y])
        )
    # wxyz, RoundNut-8 -> ring centre
    w, x, y, z = o[7:11]
    return p + 0.13 * np.array(
        [2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)]
    )


class Policy:
    def __init__(self, task, version="v2"):
        self.task = task
        self.version = version
        self.stage = "approach"
        self.time = 0

    def switch(self, label):
        self.time = 0
        self.stage = label

    def get_action(self, o):
        if self.version == "v1":
            from first import Policy as First

            return First.get_action(self, o)
        peg = self.task == "peg-insert-side"
        dis = self.task == "disassemble"
        h, p, g = o[:3], o[4:7], o[-3:]
        d = h - o[18:21]
        contact = workpoint(o, peg)
        aim = p + np.array([0.02 if peg else -0.016, 0, 0.024 if peg else 0.03])
        self.time += 1

        def move(delta, grip=1.0, speed=1.0, gain=30.0):
            a = np.empty(4)
            a[:3] = np.clip(gain * (delta - 1.8 * d), -speed, speed)
            a[3] = grip
            return a

        if self.stage == "approach":
            delta = aim - h
            if np.linalg.norm(delta[:2]) > 0.057:
                delta[2] = max(0.10 - h[2], delta[2])
            if np.linalg.norm(delta[:2]) < 0.034 and h[2] < 0.135:
                self.switch("grasp")
            return move(delta, -0.4)
        if self.stage == "grasp":
            if (self.time >= 8 and o[3] < (0.48 if peg else 0.56)) or self.time > 25:
                self.switch("lift")
            return move(aim - h)
        if self.stage == "lift":
            if contact[2] > (0.020 if peg else 0.127 if dis else 0.059):
                self.switch("align")
            return move(np.array([0.0, 0.0, 0.2 - h[2]]))
        if dis:
            return move(g + np.array([0.0, 0.0, 0.10]) - contact)
        error = g - contact
        if peg:
            if self.stage == "align":
                if np.linalg.norm(error[1:]) < 0.007:
                    self.switch("insert")
                error[0] = min(0.0, error[0] + 0.095)
            return move(error)
        if self.stage == "align":
            if np.linalg.norm(error[:2]) < 0.019:
                self.switch("lower")
            error[2] = 0.14 - contact[2]
            return move(error)
        if self.stage == "lower":
            if contact[2] < 0.065:
                self.switch("release")
            error[2] = 0.039 - contact[2]
            return move(error, speed=1.0)
        return move(np.array([0.0, 0.0, 0 if self.time < 20 else 0.23 - h[2]]), -0.8)
