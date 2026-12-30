"""Two-stroke FetchSlide policy and the learned correction for the second stroke."""

import numpy as np
from numpy.linalg import norm


def estimate(table, library):
    """Infer friction and action mixing from two recorded calibration endpoints."""

    def endpoints(row):
        return np.array([float(row[k]) for k in ("uS", "vS", "uT", "vT")])

    x = np.stack([endpoints(r) for r in library])
    y = np.array([[float(r[k]) for k in ("mu", "w")] for r in library])
    distances = np.linalg.norm(x - endpoints(table), axis=1)
    closest = np.argsort(distances)[:4]
    mu, w = np.average(y[closest], weights=(distances[closest] + 0.0001) ** -2, axis=0)
    return dict(muh=mu, wh=w)


def feature(r, ctx=None):
    a, l, b, R, x, y, h, hside, height, vx, vy, pr, ps, steps, sign = [
        float(r[k])
        for k in "a L b R x y h hside height vx vy gap gapside steps sign".split()
    ]
    values = [
        a,
        l,
        b,
        R,
        x,
        y,
        h,
        hside,
        height,
        vx,
        vy,
        pr,
        ps,
        steps,
        sign,
        float(l > 0.76),
        min(max(a - 0.20, 0), 0.1),
        max(a - 0.38, 0),
        max(x - 0.865, 0),
    ]
    if ctx is not None:
        values.extend(ctx)
    return np.array(values)


def context(row):
    return [float(row[key]) for key in ("muh", "wh")]


def features(z, k):
    # Include cross terms with a few physically relevant features only.
    return np.concatenate(
        [np.ones((len(z), 1)), z] + [z * z[:, i : i + 1] for i in range(k)], axis=1
    )


class Correct:
    def __init__(self, rows, k=4, reg=60):
        self.k = k
        Z = np.array([feature(r, context(r)) for r in rows])
        self.mid = Z.mean(0)
        self.sd = Z.std(0) + 1e-7
        z = np.clip((Z - self.mid) / self.sd, -4, 4)
        x = features(z, k)
        cmd = np.array([[float(r["dx"]) / 0.03, float(r["dy"]) / 0.05] for r in rows])
        cmd = np.hstack([cmd, cmd * z[:, 0:1], cmd * z[:, 4:5]])
        q = np.concatenate([x, cmd], axis=1)
        y = np.array([[float(r["u"]), float(r["v"]) * float(r["sign"])] for r in rows])
        weights = np.full(q.shape[1], reg)
        weights[-6:] = 10.0
        weights[0] = 0.01
        self.m = np.linalg.solve(q.T @ q + np.diag(weights), q.T @ y)

    def __call__(self, r, ctx, limits):
        z = np.clip((feature(r, context(ctx)) - self.mid) / self.sd, -4, 4)
        J = self.m[-6:-4] + z[0] * self.m[-4:-2] + z[4] * self.m[-2:]
        residual = features(z[None, :], self.k)[0] @ self.m[:-6]
        raw = -np.linalg.solve(J @ J.T + 0.000035 * np.eye(2), J @ residual)
        return np.clip(raw * [0.03, 0.05], -limits, limits)


class Controller:
    def __init__(self):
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
        return self.slide()

    def slide(self):
        """Two strokes for the selected long, oblique starts. Positions in metres."""
        h, b, g = self.hand, self.obj, self.goal
        z = 0.425
        if self.t == 1:
            d = g[:2] - b[:2]
            self.length = norm(d)
            self.dir = d / self.length
            y = abs(self.dir[1])
            # Compensation for the shape of the closed gripper.
            turn = np.interp(
                y,
                [0, 0.13, 0.25, 0.34, 0.42, 0.5, 0.6, 0.68, 0.75, 0.82, 0.90, 0.97, 1],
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
            self.dir = np.array(
                [
                    np.cos(turn) * self.dir[0] - np.sin(turn) * y,
                    np.copysign(
                        np.sin(turn) * self.dir[0] + np.cos(turn) * y, self.dir[1]
                    ),
                ]
            )
            if not (self.length > 0.76 and 0.38 < abs(self.dir[1]) < 0.448):
                raise ValueError("Expected a long oblique development shot.")
            self.back = np.array([*(b[:2] - 0.05 * self.dir), z])
        if self.t <= 2:
            return self.goto(h + [0, 0, 0.07], name="lift")
        if not self.i:
            if norm(h[:2] - self.back[:2]) > 0.003:
                return self.goto(self.back + [0, 0, 0.1])
            self.step()
        if self.i == 1:
            if norm(h - self.back) > 0.0015 and self.tick < 8:
                return self.goto(self.back, name="descend")
            self.step()
        bias = 0.045 * np.clip((abs(self.dir[1]) - 0.2) / 0.1, 0, 1)
        if self.i == 2:
            if self.tick < 3:
                self.phase = "tap"
                bias += 0.035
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
                    np.array([*(b[:2] - 0.05 * self.dir), z]), name="reset"
                )
            delta = g[:2] - b[:2]
            self.course = delta / norm(delta)
            self.course[1] *= 1.13 + 1.1 * bias
            self.course /= norm(self.course)
            self.shot = min(
                1 / self.course[0],
                np.sqrt((norm(delta) + (0.031 + 0.35 * bias)) / 0.64),
            )
            self.step()
        if self.tick < 3:
            self.phase = "strike"
            return np.array([*(self.course * self.shot), 0.0, 0.0])
        return self.goto(h + [0, 0, 0.03] if h[2] < 0.51 else h, name="coast")


class Policy(Controller):
    def __init__(self, method, ctx, adjust):
        super().__init__()
        self.limits = np.array((0.10, 0.22) if method == "free" else (0.05, 0.08))
        self.tap = 0.88 if method == "tap0.88" else 1.0
        self.context = ctx
        self.adjust = adjust
        self.prev = np.zeros(4)
        self.snap = None

    def features(self, cmd):
        sign = self.sign
        line = self.goal[:2] - self.obj[:2]
        d = np.linalg.norm(line)
        unit = line / d
        z = self.hand[:2] - self.obj[:2]
        velocity = self.v[14:16] + self.v[20:22]
        return dict(
            a=abs(self.dir[1]),
            L=self.length,
            R=d,
            b=unit[1] * sign,
            x=cmd[0],
            y=cmd[1] * sign,
            h=z @ unit,
            hside=sign * (z[1] * unit[0] - z[0] * unit[1]),
            height=self.hand[2],
            vx=velocity[0],
            vy=velocity[1] * sign,
            gap=self.prev[0],
            gapside=self.prev[1] * sign,
            steps=self.t,
            sign=sign,
        )

    def __call__(self, obs):
        cmd = super().__call__(obs)
        if self.t == 1:
            self.sign = 1 if self.dir[1] >= 0 else -1
        if self.phase == "tap":
            cmd[:2] *= self.tap
        if self.phase == "strike":
            cmd[:2] *= 1.02
            if self.snap is None:
                self.snap = self.features(cmd)
                self.offset = self.adjust(self.snap, self.context, self.limits)
            cmd[0] += self.offset[0]
            cmd[1] += self.offset[1] * self.sign
        # Precompensate for a nominal one-step mixing weight of 0.14.
        send = np.clip((cmd - 0.14 * self.prev) / (1 - 0.14), -1, 1)
        self.prev = send.copy()
        return send
