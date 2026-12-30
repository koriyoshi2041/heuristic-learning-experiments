"""Receding gate corrections for the TUM level 2 race, attitude interface."""

import numpy as np
from math import atan2, hypot
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from crazyflow.dynamics import load_params
from lsy_drone_racing.control import Controller


class Pilot(Controller):
    speed = 1.28
    preview = 0.11
    track = True

    def __init__(self, obs, info, config):
        super().__init__(obs, info, config)
        self.dt = 1.0 / config.env.freq
        self.mass = float(load_params(config.sim.dynamics, config.sim.drone)["mass"])
        self.t = 0.0
        self.nominal = obs["gates_pos"].copy()
        self.order = obs["gate_sequence"].copy()
        a, b, c, d = self.nominal
        path = [
            obs["pos"],
            [-1.28, 0.56, 0.57],
            [-0.58, 0.35, 0.72],
            [0.12, 0.37, 0.70],
            a,
            [0.86, -0.22, 0.93],
            [1.42, -0.16, 1.16],
            [1.52, 0.30, 1.20],
            b,
            [0.49, 1.17, 1.20],
            [-0.30, 1.13, 1.04],
            [-0.55, 0.42, 0.79],
            [-0.62, -0.22, 0.69],
            c,
            [-1.202, -0.29, 0.98],
            [-1.17, -0.78, 1.32],
            [-0.90, -1.14, 1.21],
            [-0.47, -1.124, 1.20],
            d,
            [0.77, -0.69, 1.20],
            [1.42, -0.16, 1.20],
            [1.52, 0.30, 1.20],
            b,
            [0.53, 1.13, 1.20],
        ]
        segment = [
            0.0,
            0.84,
            0.72,
            0.68,
            0.48,
            0.68,
            0.61,
            0.56,
            0.76,
            0.70,
            0.78,
            0.75,
            0.65,
            0.56,
            0.50,
            0.56,
            0.52,
            0.55,
            0.92,
            0.80,
            0.74,
            0.58,
            0.76,
            0.85,
        ]
        self.knots = np.cumsum(segment)
        self.center = self.knots[[4, 8, 13, 18, 22]]
        self.plan = CubicSpline(self.knots, path, bc_type="clamped")
        self.vel = self.plan.derivative()
        self.acc = self.vel.derivative()
        self.prev = None
        self.bias = 0.0
        self.first = np.full(4, np.inf)
        self.integral = np.zeros(3)

    def route(self, t, obs):
        p, v, a = self.plan(t), self.vel(t), self.acc(t)
        if self.track:
            self.first = np.minimum(
                self.first, np.where(obs["gates_visited"], t, np.inf)
            )
            # If the pole is directly in the exit lane, shorten the bank.
            # The bump and its slope vanish at both ends of this interval.
            phase = t - self.center[2] + 0.115
            if 0 < phase < 1.10 and obs["obstacles_visited"][2]:
                dx, dy = obs["gates_pos"][2, :2] - obs["obstacles_pos"][2, :2]
                tight = np.clip((0.315 - dx) / 0.085, 0.0, 1.0) * np.clip(
                    (0.225 - abs(dy)) / 0.10, 0.0, 1.0
                )
                offset = tight * np.array([0.048, 0.123 if dy > 0 else -0.162, 0.0])
                w = 2 * np.pi / 1.10
                p += 0.5 * offset * (1 - np.cos(w * phase))
                v += 0.5 * offset * w * np.sin(w * phase)
                a += 0.5 * offset * w * w * np.cos(w * phase)
            # A post on the outside shoulder calls for earlier braking.
            phase = t - self.center[2] + 0.11
            if 0 < phase < 0.69 and obs["obstacles_visited"][2]:
                dx, dy = obs["gates_pos"][2, :2] - obs["obstacles_pos"][2, :2]
                peak = min(max(0.286 - dx, 0.0), 0.031) * np.clip(-dy / 0.045, 0.0, 1.0)
                w = 2 * np.pi / 0.69
                p[0] += 0.5 * peak * (1 - np.cos(w * phase))
                v[0] += 0.5 * peak * w * np.sin(w * phase)
                a[0] += 0.5 * peak * w * w * np.cos(w * phase)
            # For a gate shifted toward the post, the upper rim can catch
            # the climbing vehicle as it banks. Use the free depth of the
            # exit corridor, reserving the last 33 cm for tight exits.
            phase = t - self.center[2] - 0.02
            if 0 < phase < 1.24 and obs["obstacles_visited"][2]:
                gx = obs["gates_pos"][2, 0]
                gap = gx - obs["obstacles_pos"][2, 0]
                depth = min(max(gap - 0.33, 0), max(-gx - 1.08, 0), 0.052)
                w = 2 * np.pi / 1.24
                p[0] -= 0.5 * depth * (1 - np.cos(w * phase))
                v[0] -= 0.5 * depth * w * np.sin(w * phase)
                a[0] -= 0.5 * depth * w * w * np.cos(w * phase)
            # Hold depth until the vehicle clears the upper bar of a tilted gate.
            phase = t - self.center[2] - 0.27
            if 0 < phase < 0.77 and obs["obstacles_visited"][2]:
                dx, dy = obs["gates_pos"][2, :2] - obs["obstacles_pos"][2, :2]
                peak = (
                    np.clip((0.32 - dx) * 0.52, 0.0, 0.033)
                    * np.clip((dy + 0.02) / 0.07, 0.0, 1.0)
                    * np.clip((0.16 - dy) / 0.04, 0.0, 1.0)
                )
                w = 2 * np.pi / 0.77
                p[0] -= 0.5 * peak * (1 - np.cos(w * phase))
                v[0] -= 0.5 * peak * w * np.sin(w * phase)
                a[0] -= 0.5 * peak * w * w * np.cos(w * phase)
            # Once above the frame, pull in early if the pole lies along the exit.
            phase = t - self.center[2] - 0.34
            if 0 < phase < 0.94 and obs["obstacles_visited"][2]:
                dx, dy = obs["gates_pos"][2, :2] - obs["obstacles_pos"][2, :2]
                peak = np.clip(0.283 - dx, 0.0, 0.067) * np.clip(dy / 0.12, 0.0, 1.0)
                w = 2 * np.pi / 0.94
                p[0] += 0.5 * peak * (1 - np.cos(w * phase))
                v[0] += 0.5 * peak * w * np.sin(w * phase)
                a[0] += 0.5 * peak * w * w * np.cos(w * phase)
            # Preserve room around the last pole before cutting in to gate four.
            phase = t - self.center[3] + 1.38
            if 0 < phase < 1.28 and obs["obstacles_visited"][3]:
                peak = np.clip((-obs["obstacles_pos"][3, 1] - 0.81) * 0.90, 0.0, 0.078)
                # A pole on the inside of the bend needs an earlier detour.
                ox, oy = obs["obstacles_pos"][3, :2]
                peak = max(
                    peak,
                    np.clip((ox + 0.515) * 1.38, 0.0, 0.154)
                    * np.clip((-oy - 0.69) / 0.095, 0.0, 1.0),
                )
                w = 2 * np.pi / 1.28
                p[1] -= 0.5 * peak * (1 - np.cos(w * phase))
                v[1] -= 0.5 * peak * w * np.sin(w * phase)
                a[1] -= 0.5 * peak * w * w * np.cos(w * phase)
            for gate, when in zip(self.order, self.center):
                direction = 1 if t <= when else -1
                span = min(1.03, when - self.first[gate]) if t <= when else 0.80
                if t > when and gate == 2 and t < when + 1.18:
                    span = 1.14
                if self.first[gate] > t or span < 0.001 or abs(when - t) > span:
                    continue
                shift = obs["gates_pos"][gate] - self.nominal[gate]
                if gate == 3:
                    shift[1] += 0.025 if shift[1] > 0 else 0.0
                u = 1 - abs(when - t) / span
                p += shift * (u * u * (3 - 2 * u))
                v += shift * (6 * u * (1 - u) * direction / span)
                a += shift * ((6 - 12 * u) / span**2)
        return p, v * self.speed, a * self.speed**2

    def compute_control(self, obs, info=None):
        t = min(self.t * self.speed, self.knots[-1])
        self.t += self.dt
        p, v, a = self.route(t, obs)
        pred = min(t + self.preview * self.speed, self.knots[-1])
        a[:2] = self.route(pred, obs)[2][:2]
        self.ref = p
        vel = obs["vel"]
        error = p - obs["pos"]
        self.integral = np.clip(self.integral + error * self.dt, -0.1, 0.1)
        z = Rotation.from_quat(obs["quat"]).as_matrix()[2, 2]
        if self.prev is not None:
            vz, f = self.prev
            measured = (vel[2] - vz) / self.dt + 9.81
            self.bias = 0.94 * self.bias + 0.06 * np.clip(f * z - measured, -3.0, 3.0)
        f = (
            a
            + [19.0, 19.0, 49.0] * error
            + [6.1, 6.1, 11.5] * (v - vel)
            + [3, 3, 4] * self.integral
        )
        f[2] += 9.81 + self.bias
        pitch = atan2(f[0], f[2])
        roll = atan2(-f[1], hypot(f[0], f[2]))
        thrust = np.clip(f[2] / max(0.75, z), 1.0, 21.0)
        self.prev = vel[2], thrust
        return np.array(
            [
                np.clip(roll, -0.55, 0.55),
                np.clip(pitch, -0.55, 0.55),
                0.0,
                self.mass * thrust,
            ],
            np.float32,
        )

    def step_callback(self, *args):
        return self.t * self.speed > self.knots[-1]
