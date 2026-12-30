"""Randomized starts and two timed disturbances, indexed by seed."""

from functools import lru_cache
import numpy as np
import mujoco as mj
import sim
from controller import h as HOME


def scene(m, seed):
    rng = np.random.default_rng(seed)
    d = mj.MjData(m)
    d.ctrl[:] = d.qpos[:16] = HOME
    for i, n in enumerate("JEPA"):
        t = rng.uniform(-0.50, 0.50)
        d.joint(n).qpos[:] = [
            0.119 * (i - 1.5) + rng.uniform(-0.018, 0.018),
            rng.uniform(0.034, 0.111),
            0.012,
            np.cos(t / 2),
            0,
            0,
            np.sin(t / 2),
        ]
    mj.mj_forward(m, d)
    return d


goal = np.array([[0.089 * (i - 1.5), -0.092, 0.012] for i in range(4)])


def forces(seed):
    rng = np.random.default_rng(seed + 990321)
    for start in [rng.integers(550, 590), rng.integers(755, 810)]:
        t = rng.uniform(-0.5, 0.5)
        f = rng.uniform(0.29, 0.38)
        yield (
            int(start),
            np.tile([f * np.sin(t), f * np.cos(t), 0, 0, 0, 0, 0], (20, 1)),
        )


@lru_cache
def make(t):
    return sim.load(t)


def setup(t, i, group):
    m = make(t)
    R = np.random.default_rng(i)
    kicks = {}
    if t == "jepa":
        d = scene(m, i)
        if group == "hard":
            for k, F in forces(i):
                for j in (k, k + 1):
                    kicks[j] = F.copy()
        return m, d, goal, "J", kicks
    d = mj.MjData(m)
    d.ctrl[:] = d.qpos[:16] = HOME
    target = None

    def free(name, xy, z, yaw):
        d.joint(name).qpos[:] = [*xy, z, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]

    if t == "cube":
        free(
            "cube",
            R.uniform([-0.065, -0.085], [0.02, 0.063]),
            0.0315,
            R.uniform(-0.42, 0.42),
        )
    if t == "pen":
        m.body("cup").pos[:2] = R.uniform([-0.022, 0.018], [0.022, 0.058])
        for j, n in enumerate(["pen", "red"]):
            free(
                n,
                R.uniform([0.112, -0.09], [0.176, -0.018]) * [2 * j - 1, 1],
                0.0098,
                j * np.pi + (1 - 2 * j) * R.uniform(-0.70, -0.26),
            )
    if t == "airpods":
        c = R.uniform([-0.016, -0.034, 0], [0.014, -0.004, 0])
        m.body("case").pos[:] = c
        free(
            "ear",
            R.uniform([0.096, -0.078], [0.182, -0.006]),
            0.008,
            np.pi + R.uniform(0.52, 0.95),
        )
        target = np.array([c + [-0.0155, 0, 0.029]])
    mj.mj_forward(m, d)
    mj.mj_step(m, d, nstep=40)
    mj.mj_fwdPosition(m, d)
    return m, d, target, None, kicks
