"""Center or swivel when the handle is nearly parallel to the closing axis."""

import numpy as np
from controller import Policy as Fast
from first import Policy as Slow


class Sideways(Fast):
    def get_action(self, o):
        if not hasattr(self, "wide"):
            self.wide = o[4] - o[-3] < 0.09
            self.narrow = abs(o[4] - o[-3]) < 0.035
        if not self.wide:
            return super().get_action(o)
        if self.narrow:
            h, p = o[:3], o[4:7]
            sign = np.sign(p[1] - o[-2])
            delta = p - h
            if self.stage == "approach":
                delta += np.array([-0.065, 0.05 * sign, 0.03])
                if np.linalg.norm(delta[:2]) > 0.03:
                    delta[2] = 0.12 - h[2]
                if np.linalg.norm(delta) < 0.012:
                    self.switch("rotate")
            elif self.stage == "rotate":
                delta += np.array([0.014, 0.05 * sign, 0.03])
                if p[0] - o[-3] > 0.085:
                    self.switch("rise")
            else:
                delta = np.array([0.0, 0.0, 0.16 - h[2]])
                if h[2] > 0.135:
                    self.narrow = False
                    self.wide = False
                    self.switch("approach")
            return np.r_[np.clip(25 * (delta - 1.8 * (h - o[18:21])), -1.0, 1.0), -0.6]
        if self.stage in ("approach", "grasp"):
            o = o.copy()
            o[4] += 0.016
        return Slow.get_action(self, o)
