"""Position-based controller and prediction model for FetchPush."""

import csv
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from numpy.linalg import norm

HERE = Path(__file__).resolve().parent


class Controller:
    def __init__(self, task, version=0, **params):
        self.task = task
        self.ver = version
        self.params = params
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
        return getattr(self, self.task)(**self.params)

    def push(self, speed=0.35):
        return self.axis_push(speed)


with (HERE / "motion_fit.csv").open() as f:
    FIT = np.array([[float(r[k]) for k in "xyz"] for r in csv.DictReader(f)])


@dataclass(frozen=True)
class Params:
    # lead=0 (current observations), 1 (one queued command), or a fixed fraction.
    kind: str = "cmd"
    lead: float = 0.0
    contact: str = "gap"
    gap: float = 0.041
    inertia: float = 0.18
    gain: float = 25.0
    clear: float = 0.491
    travel: float = 0.505
    align: float = 0.009
    back: float = 0.062
    lower: float = 0.435
    push: float = 0.76
    brake: float = 0.40
    near: float = 0.065
    exit: float = 0.023
    offset: float = 0.014
    done: float = 0.019
    lift: float = 0.07


class Drive(Controller):
    """C with adjustable alignment, approach, contact and braking thresholds."""

    def __init__(self, cfg):
        super().__init__("push", 3)
        self.cfg = cfg

    def axis_push(self, speed):
        c = self.cfg
        h, b, g = self.hand, self.obj, self.goal
        d = g[:2] - b[:2]
        if norm(d) < (0.019 if self.t == 1 else c.done) or self.i == 3:
            self.i = 3
            return self.goto(h + [0, 0, 0.03] if h[2] < 0.50 else h, name="stop")
        if self.i == 0:
            self.j = int(np.argmax(abs(d)))
            if b[0] > 1.45 and d[0] < -0.035:
                self.j = 0
            self.sign = np.sign(d[self.j])
        j = self.j
        target = b.copy()
        target[2] = 0.426
        if self.i == 0:
            target[j] -= c.back * self.sign
            if h[2] < c.clear and self.tick < 4:
                return self.goto(h + [0, 0, 0.08], name="lift")
            if norm((target - h)[:2]) > c.align:
                target[2] = c.travel
                return self.goto(target, gain=c.gain)
            self.step()
        if self.i == 1:
            target[j] = b[j] - c.back * self.sign
            if h[2] > c.lower:
                return self.goto(target, gain=c.gain, name="descend")
            self.step()
        if self.i == 2:
            if d[j] * self.sign < c.exit:
                self.i = self.tick = 0
                return self.goto(h + [0, 0, c.lift], name="lift")
            target[j] = b[j] - c.offset * self.sign
            if d[j] * self.sign < c.near:
                return self.goto(target, limit=c.brake, name="brake")
            return self.goto(target, limit=c.push, name="push")
        raise AssertionError("Invalid phase")


def project(p, v, command, state, c):
    # Advance one observation using an outstanding command. No physics state.
    nxt = p.copy()
    if c.kind == "velocity":
        dh = v[:3]
    elif c.kind == "cmd":
        dh = 0.031 * command[:3]
    elif c.kind == "fit":
        dh = command[:3] @ FIT[:3] + v[:3] @ FIT[3:6] + FIT[6]
    else:
        raise ValueError(c.kind)
    nxt[:3] += dh
    if c.contact == "velocity":
        nxt[3:5] += v[3:5]
    elif c.contact == "gap":
        nxt[3:5] += c.inertia * v[3:5]
        phase, j, sign = state
        if phase in ("brake", "push"):
            # The pusher can catch the object on its active axis but cannot pull it.
            if abs(nxt[1 - j] - p[4 - j]) < 0.032 and nxt[2] < 0.447:
                gap = (nxt[3 + j] - nxt[j]) * sign
                nxt[3 + j] += sign * min(0.036, max(0.0, c.gap - gap))
    else:
        assert c.contact == "still"
    return nxt


class Predictor:
    """A fixed controller, or select anticipation using the first observed hand motion."""

    def __init__(self, normal, delayed=None, mode="fixed"):
        self.normal = normal
        self.delayed = delayed
        self.mode = mode
        self.base = Drive(normal)
        self.prev = None
        self.sent = []
        self.context = []
        self.responses = []
        self.locked = False
        self.ticks = 0
        self.applied_lead = 0.0

    def __call__(self, p, g):
        t = len(self.sent)
        v = p - self.prev if t else np.zeros(6)
        if t and not self.locked:
            a = self.sent[0][:3]
            z = float((v[:3] @ a) / max(a @ a, 1e-9))
            self.responses.append(z)
            if z > 0.015:
                self.ticks = t - 1
                self.locked = True
            else:
                self.ticks = t
                self.locked = t >= 2
        c = self.normal
        lead = c.lead
        if self.mode != "fixed" and t:
            if self.mode == "response":
                lag = self.ticks
            elif self.mode == "reverse":
                lag = 0 if self.ticks else 1
            else:
                raise ValueError(self.mode)
            if lag:
                c = self.delayed
                lead = c.lead * lag
        self.applied_lead = lead
        self.base.cfg = c
        estimate = p.copy()
        advance = min(t, lead)
        depth = int(np.ceil(advance))
        for ix in range(depth):
            q = project(
                estimate, v, self.sent[-depth + ix], self.context[-depth + ix], c
            )
            weight = min(1.0, advance - ix)
            v = q - estimate
            estimate = estimate + weight * v
        a = self.base(dict(observation=estimate, desired_goal=g))
        self.prev = p.copy()
        self.sent.append(a.copy())
        self.context.append(
            (
                self.base.phase,
                getattr(self.base, "j", None),
                getattr(self.base, "sign", None),
            )
        )
        return a
