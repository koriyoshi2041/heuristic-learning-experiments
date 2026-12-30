"""Masked responses and the reference matrix update."""

from dataclasses import replace
import math
import json
import numpy as np
from pathlib import Path
from control import Params, Predictor, FIT

BASE = Params(
    **json.loads((Path(__file__).resolve().parent / "settings.json").read_text())
)
INV = np.linalg.inv(FIT[:2, :2])
slots = "DRGB"
dead = [0.014, 0.16, 0.13, 0.062]
hand = [(1.0, x) for x in dead]


def xy(a):
    return complex(a[0], a[1])


class Reserve:
    def __init__(self, mask, settings):
        self.mask = mask
        self.cfg = settings
        self.ctrl = Predictor(BASE)
        self.prev = None
        self.vel = np.zeros(3)
        self.sent = []
        self.depth = 0
        self.started = False
        self.bias = 0j
        self.theta = 0.0
        self.gain = 1.0
        self.ticks = [0, 0, 0, 0]

    def __call__(self, p, g):
        t = len(self.sent)
        d, r, s, b = self.cfg
        if t:
            v = p[:3] - self.prev
            if not self.started:
                self.started = v[2] > d[1] or t >= 3
                if not self.started and self.mask & 1:
                    self.depth = t
                    self.ctrl.normal = replace(BASE, lead=min(float(t), t * d[0]))
            j = t - 1 - self.depth
            if j >= 0 and self.started:
                q = self.sent[j]
                a = xy(q)
                z = xy(
                    (v[:2] - self.vel @ FIT[3:6, :2] - FIT[6, :2] - q[2] * FIT[2, :2])
                    @ INV
                )
                # The first commanded lift has no horizontal component. Estimate constant drift.
                if j == 0 and abs(a) < 1e-6 and self.mask & 8:
                    if abs(z) > b[1]:
                        self.bias = b[0] * z
                # Adapt only while the fingers are above the block.
                if abs(a) > 0.29 and self.prev[2] > 0.454 and (self.mask & 6):
                    ratio = (z - self.bias) / a
                    if 0.18 < abs(ratio) < 2.6:
                        theta = math.atan2(ratio.imag, ratio.real)
                        if self.mask & 2:
                            self.theta = r[0] * theta if abs(theta) > r[1] else 0.0
                        if self.mask & 4:
                            self.gain = (
                                min(2.1, max(0.45, 1.0 + s[0] * (abs(ratio) - 1.0)))
                                if abs(abs(ratio) - 1) > s[1]
                                else 1.0
                            )
            self.vel = v
        act = self.ctrl(p, g)
        out = act.copy()
        u = xy(out) - self.bias
        if self.ctrl.applied_lead:
            self.ticks[0] += 1
        if self.bias:
            self.ticks[3] += 1
        if self.theta and u:
            self.ticks[1] += 1
            u *= complex(math.cos(self.theta), -math.sin(self.theta))
        if self.gain != 1 and u:
            self.ticks[2] += 1
            u /= self.gain
        out[:2] = np.clip([u.real, u.imag], -1, 1)
        self.sent.append(out)
        self.prev = p[:3].copy()
        return out


class Overlay:
    def __init__(self, method, seed, cap, gain):
        self.ctrl = Predictor(BASE, replace(BASE, lead=1.0), "response")
        self.method = method
        assert method == "full"
        self.bank = np.eye(4)
        self.cap = cap
        self.gain = gain
        self.memory = np.zeros((2, 2))
        self.last = None
        self.effort = 0.0
        self.maximum = 0.0

    def act(self, p, g, trace):
        base = self.ctrl(p, g)
        a = base[:2]
        if self.last is None:
            v = np.zeros(3)
        else:
            prev, vel, ref, sent = self.last
            v = p[:3] - prev
            observed = (
                v[:2] - vel @ FIT[3:6, :2] - FIT[6, :2] - sent[2] * FIT[2, :2]
            ) @ INV
            error = ref - observed
            # All observers use the same error, ridge and forgetting factor.
            raw = np.outer(error, ref) / (ref @ ref + 0.10)
            update = (self.bank @ raw.ravel()).reshape(2, 2)
            update *= np.linalg.norm(raw) / max(np.linalg.norm(update), 1e-12)
            self.memory = 0.97 * self.memory + self.gain * update
            self.memory *= min(1.0, 0.75 / max(np.linalg.norm(self.memory), 1e-12))
        r = self.memory @ a
        r *= min(1.0, self.cap / max(np.linalg.norm(r), 1e-12))
        z = base.copy()
        z[:2] = np.clip(a + r, -1.0, 1.0)
        force = float(np.linalg.norm(z[:2] - a))
        self.effort += force**2
        self.maximum = max(self.maximum, force)
        self.last = (p[:3].copy(), v, a.copy(), z)
        if trace is not None:
            trace.append([*p[:6], *g, *base[:3], *z[:3], *self.memory.ravel()])
        return z
