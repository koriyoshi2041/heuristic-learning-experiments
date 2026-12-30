import numpy as np


class Driver:
    def __init__(self, version):
        if version not in (0,4):
            raise ValueError("Use 0 (fixed) or 4 (adaptive)")
        self.v = version
        self.t = 0
        self.note = []
        self.turn = 0.0

    def __call__(self, img):
        self.t += 1
        speed = max(0, (int(img[85:95, 12:15, 0].sum()) - 110) / 30)
        mask = (img[:, :, 1] < 155) & (img[:, :, 0] > 65) & (img[:, :, 0] < 145)
        if self.v in (0, 4):
            cols = np.flatnonzero(mask[54])
            if len(cols):
                group = min(
                    np.split(cols, np.where(np.diff(cols) > 1)[0] + 1),
                    key=lambda g: abs(g.mean() - 47.5),
                )
                self.turn = float(np.clip((group.mean() - 47.5) * 0.032, -1, 1))
            target = 54
        if self.v >= 1:
            # Distance before a straight continuation would cross the road edge.
            ahead = np.flatnonzero(~mask[64:3:-1, 46:50].all(axis=1))
            clear = int(ahead[0]) if len(ahead) else 61
            target = 50 + 0.87 * max(0, clear - 19)
            if self.t < 22:
                self.turn = 0.0
            if self.t < 45:
                target = 65
        self.note = [speed, target]
        gas = 0.65
        if self.v == 4 and abs(self.turn) < 0.045 and clear > 49 and speed > 50:
            gas = 0.99
        return np.array(
            [
                self.turn,
                min(gas, max(0, (target - speed) * 0.09)),
                min(0.3, max(0, (speed - target - 2) * 0.025)),
            ]
        )
