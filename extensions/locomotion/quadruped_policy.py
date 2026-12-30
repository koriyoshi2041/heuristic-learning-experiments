"""DMC Quadruped. One instance per reset. Hold each command for two suite steps."""

import numpy as np

gains = np.array(
    [
        7.785433358893748,
        -0.2990776672281512,
        0.5045192049415281,
        3.0551167889086965,
        0.5230964059744168,
        -0.893821634901954,
        0.2812786014636053,
        3.75646731571719,
        0.37084669444738927,
        -0.5379769701780465,
        -2.1823660717431057,
        -0.16390628849816496,
        2.2693921916625897,
        0.1415681884346316,
        0.16123125710068575,
        1.5048821672132782,
        0.8671661179067549,
        -0.32326065461976505,
        3.3554588640946386,
        3.4913929893689923,
    ]
)
flip = np.repeat(
    [
        [
            -1.0,
            1.1,
            0.8,
            0.4057037846963235,
            1.1,
            -0.8,
            -1.0,
            -1.0,
            -0.8,
            -1.0,
            1.1,
            0.8,
        ],
        [1.0, 1.1, 0.8, 1.0, -1.0, -0.8, -1.0, -1.0, 0.8, 1.0, 1.1, -0.8],
        [
            1.0,
            1.1,
            -0.8,
            -1.0,
            -1.0,
            0.8,
            1.0,
            1.1,
            -0.5008084816045508,
            -1.0,
            -1.0,
            -0.8,
        ],
        [
            1.0,
            -1.0,
            0.8,
            0.16238295363191513,
            -1.0,
            0.8,
            1.0,
            -1.0,
            -0.8,
            -1.0,
            -1.0,
            -0.8,
        ],
    ],
    [5, 7, 6, 8],
    axis=0,
)


class Gait:
    def __init__(self, walk=False, extra_rest=False):
        self.walk, self.extra_rest = walk, extra_rest
        self.phase, self.t = "settle", 0
        p = gains
        x = 2 * np.pi * np.arange(501)[:, None] / np.clip(p[0], 6, 19)
        x = x + [0, np.pi, 0, np.pi]
        x[:, 2:] += p[1]
        a = np.empty((501, 4, 3))
        for j in range(2):
            legs = slice(2 * j, 2 * j + 2)
            for i in range(3):
                k = 2 + 9 * j + 3 * i
                a[:, legs, i] = (
                    p[k] + p[k + 1] * np.sin(x[:, legs]) + p[k + 2] * np.cos(x[:, legs])
                )
        a[:, :, 0] *= [1, -1, -1, 1]
        self.trot = np.clip(a, [-1, -1, -0.8], [1, 1.1, 0.8]).reshape(-1, 12)

    def action(self, obs):
        up = float(obs["torso_upright"])
        spin = np.linalg.norm(obs["imu"][3:5])
        if self.phase == "settle":
            wait = 29
            if up > 0.88 and spin < 1.9:
                wait = 3
            if up < -0.91 and spin < 1.9:
                wait = 4
            if up > 0.96 and spin < 1:
                wait = 1
            if self.extra_rest and up > 0.75:
                wait = 8 if up > 0.96 and spin < 1.25 else 18
            if self.t >= wait:
                if up > 0.75:
                    self.phase = "trot"
                elif up < -0.65 or self.t >= wait + 12:
                    self.phase = "roll"
                else:
                    self.t += 1
                    return np.zeros(12)
                self.t = 0
        if (self.phase == "roll" and self.t >= len(flip)) or (
            self.phase == "trot" and up < 0.26
        ):
            self.phase, self.t = "settle", 0
        t = self.t
        self.t += 1
        if self.phase == "roll":
            return flip[t]
        if self.phase == "trot":
            a = self.trot[t] * min(1.0, self.t / 7)
            if self.walk:
                return a * 0.65
            return a * (0.65 + 0.35 * np.clip((self.t - 15) / 25, 0, 1))
        return np.zeros(12)
