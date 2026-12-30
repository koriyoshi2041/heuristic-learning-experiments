"""Update the ten target positions consumed by a frozen PPO tracker."""

import numpy as np
from lsy_drone_racing.control.attitude_rl import AttitudeRL
from manual import Pilot as Planner


class Frozen(AttitudeRL):
    """Use NumPy for the deterministic forward pass, matching the measured runs."""

    def __init__(self, obs, info, config):
        super().__init__(obs, info, config)
        net = self.agent.actor_mean
        self.layers = [
            (net[i].weight.detach().numpy(), net[i].bias.detach().numpy())
            for i in (0, 2, 4)
        ]

    def compute_control(self, obs, info=None):
        self._finished = self._tick >= len(self.trajectory) - 1
        command = self._obs_rl(obs)
        for weight, bias in self.layers:
            command = np.tanh(weight @ command + bias)
        self.last_action = command.copy()
        command[2] = 0.0
        return self._scale_actions(command).astype(np.float32)


class Waypoints(Frozen):
    def __init__(self, obs, info, config):
        super().__init__(obs, info, config)
        self.plan = Planner(obs, info, config)
        self.samples = self.sample_offsets / self.freq
        self.live = True
        self.extend_exit = False

    def targets(self, obs):
        plan = self.plan
        times = np.minimum(self._tick / self.freq + self.samples, plan.knots[-1])
        points = plan.plan(times)
        if not self.live:
            return points
        plan.first = np.minimum(
            plan.first, np.where(obs["gates_visited"], times[0], np.inf)
        )
        for gate, when in zip(plan.order, plan.center):
            if not np.isfinite(plan.first[gate]):
                continue
            entry = max(0.05, min(1.03, when - plan.first[gate]))
            span = 0.80
            if gate == 2:
                gap = obs["gates_pos"][2, 0] - obs["obstacles_pos"][2, 0]
                span = np.clip(0.65 + 3.9 * (gap - 0.225), 0.65, 1.16)
            duration = np.where(times <= when, entry, span)
            u = np.clip(1 - abs(times - when) / duration, 0.0, 1.0)
            points += np.outer(
                u * u * (3 - 2 * u), obs["gates_pos"][gate] - plan.nominal[gate]
            )
            if self.extend_exit and gate == 2:
                dist = np.clip(gap - 0.355, 0.0, 0.09)
                h = np.clip(1.0 - abs(times - when - 0.265) / 0.63, 0.0, 1.0)
                points[:, 0] -= dist * h * h * (3.0 - 2.0 * h)
        return points

    def compute_control(self, obs, info=None):
        idx = np.minimum(self._tick + self.sample_offsets, len(self.trajectory) - 1)
        self.trajectory[idx] = self.targets(obs)
        return super().compute_control(obs, info)

    def step_callback(self, *args):
        self._tick += 1
        return self._tick / self.freq > self.plan.knots[-1] or self._finished
