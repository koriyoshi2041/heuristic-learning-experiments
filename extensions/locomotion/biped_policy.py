"""Instantiate Step() once per episode and give step_heuristic the Gymnasium observation."""

import numpy as np

PARAMS = [
    -0.08680084568406027,
    0.05322804053937498,
    0.3089983550103922,
    0.24668153582264418,
    1.730241354130287,
    -0.5135502683155128,
    0.2591505093816917,
    1.3484523377161965,
    0.35815190280550735,
    0.035996324796050735,
    3.4502681256957253,
    -0.02236335091924982,
    0.9609031664649039,
    2.0767925569036993,
    8.870674843128633,
    -0.08310236227519416,
    0.584326228660911,
    -0.2421433305097617,
    0.7454623798162974,
    0.0172357744769125,
]


class Step:
    def __init__(self, p=PARAMS):
        self.p = p
        self.mode = self.leg = 0
        self.k = p[0]

    def step_heuristic(self, s):
        (
            target,
            rate,
            fast,
            threshold,
            reach,
            tuck,
            plant,
            push,
            kh,
            dh,
            kk,
            dk,
            b,
            db,
            dz,
            bias,
            foot,
            heel,
            release,
            extend,
        ) = self.p[:20]
        i = self.leg
        j = 1 - i
        h, w, u, v, A, B, C, D, T, E, F, G, H, U = map(float, s[:14])
        hip = (A, E)
        knee = (C, G)
        contact = (T, U)
        x = y = 0
        if self.mode == 0:
            self.k = min(target, self.k + rate * (1 + (u > fast)))
            x, y = reach, tuck
            if hip[j] < threshold:
                self.mode = 1
        if self.mode == 1:
            x, y = plant + foot * (u - fast) + heel * h, target
            if contact[i]:
                self.mode = 2
                self.k = min(knee[i], target)
        if self.mode == 2:
            x, y = hip[i], self.k
            if knee[j] > release or u > 1.2 * fast:
                self.leg = j
                self.mode = 0
            z = push
        else:
            z = self.k
        a = b * (h - bias) + db * w
        m = [a - dh * B, a - dh * F]
        m[i] += kh * (x - hip[i])
        m[j] += extend
        k = [-dk * D - dz * v, -dk * H - dz * v]
        k[i] += kk * (y - knee[i])
        k[j] += kk * (z - knee[j])
        if len(self.p) > 20:
            onset, kick, lift, lean, brake, reachboost = self.p[20:]
            hurry = max(0, min(1, (u - onset) * 8))
            m[j] += hurry * (brake + lean * (h + 0.13))
            m[i] += hurry * (reachboost + lean * (h + 0.13))
            k[i] += hurry * lift
            k[j] -= hurry * kick
        return np.clip(np.array([m[0], k[0], m[1], k[1]], np.float32), -1, 1)
