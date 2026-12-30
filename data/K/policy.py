"""The policy receives only observed poses, wrist marks and arm encoders."""

from types import SimpleNamespace
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

I = np.eye(3)
MARK = 0.085  # hypothetical fiducial, 45 mm back from the virtual grasp point


class View:
    """External adaptive.py holds references to mutable, detached pose arrays."""

    def __init__(self, controls, pos, rotation):
        self.ctrl = controls.copy()
        self.target = SimpleNamespace(xpos=pos.copy(), xmat=rotation.flatten())

    def body(self, name):
        assert name == "cube"
        return self.target

    def update(self, p, r):
        self.target.xpos[:] = p
        self.target.xmat[:] = r.reshape(-1)


def forward(model, encoders):
    state = mj.MjData(model)
    arms = [state.body(arm + "tool") for arm in "LR"]
    points = []
    for row in encoders:
        state.qpos[:16] = row
        mj.mj_kinematics(model, state)
        points.append([b.xpos + MARK * b.xmat.reshape(3, 3)[:, 2] for b in arms])
    return np.array(points)


def project(mat):
    u, _, vt = np.linalg.svd(mat)
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    return u @ vt


def register(seen, known, kind):
    # Mapping from the reported frame back to the base/world coordinates.
    x, y = seen.reshape(-1, 3), known.reshape(-1, 3)
    xm, ym = x.mean(0), y.mean(0)
    if kind == "shift":
        r = I
    elif kind == "pair":
        # Minimum-angle 3D rotation of the line joining the two hands.
        a, b = (np.diff(z, axis=1).mean(axis=(0, 1)) for z in (seen, known))
        r = Rotation.align_vectors(b, a)[0].as_matrix()
    elif kind == "full":
        r = project((y - ym).T @ (x - xm))
    else:
        raise KeyError(kind)
    return r, ym - r @ xm


def upright(seen, known, top):
    # The cube is sitting on its base. Its observed normal supplies gravity.
    level = Rotation.align_vectors(I[2], top)[0].as_matrix()
    a, b = (np.diff(z, axis=1).mean(axis=(0, 1)) for z in (seen, known))
    a = level @ a
    yaw = np.arctan2(b[1], b[0]) - np.arctan2(a[1], a[0])
    r = Rotation.from_euler("z", yaw).as_matrix() @ level
    return r, known.mean((0, 1)) - r @ seen.mean((0, 1))


def sync(marks, fk):
    # Compare wrist motion with encoder histories. Ignore the duplicated start.
    candidates = []
    for lag in range(7):
        y = fk[: len(fk) - lag]
        x = marks[lag:]
        r, t = register(x, y, "full")
        mse = np.mean((x @ r.T + t - y) ** 2)
        candidates.append((mse, lag, r, t))
    return min(candidates, key=lambda item: item[0])


def estimate(method, poses, rotations, marks, fk):
    if method == "raw":
        return poses[-1], rotations[-1], I, np.zeros(3)
    p = poses.mean(0)
    a = project(rotations.mean(0))
    if method == "avg":
        return p, a, I, np.zeros(3)
    if method == "sync":
        _, _, r, t = sync(marks, fk)
    elif method in ("level", "start"):
        s = slice(0, 1) if method == "start" else slice(None)
        r, t = upright(marks[s], fk[s], a[:, 2])
    else:
        r, t = register(marks, fk, method)
    return r @ p + t, r @ a, r, t


def tap(model, ctrl, corrected, observed, axes, enc):
    """One optional probe from hover. The only feedback is joint angle data."""
    from readable import ik

    xy = corrected[:2] - observed[:2]
    yaw = np.arctan2(axes[1, 0], axes[0, 0])
    level = Rotation.from_euler("z", yaw).as_matrix()
    local = level[:2, :2].T @ xy
    axis = np.argmax(abs(local))
    depth = np.clip(0.0315 - abs(local[axis]) / 2, 0.006, 0.022)
    target = corrected[:2] + np.sign(local[axis]) * depth * level[:2, axis]
    rotation = level * [1, -1, -1]
    up = ik(model, 0, [*target, 0.092], rotation, ctrl[:6])
    down = ik(model, 0, [*target, 0.0675], rotation, up)

    def path(a, b, n):
        for f in np.linspace(0, 1, n + 1)[1:]:
            yield a + (b - a) * f * f * (3 - 2 * f)

    hi = np.r_[up, 0.0005, 0.0005, ctrl[8:]]
    lo = np.r_[down, 0.0005, 0.0005, ctrl[8:]]
    yield from path(ctrl, hi, 15)
    yield from path(hi, lo, 12)
    yield from [lo] * 4
    state = mj.MjData(model)
    state.qpos[:16] = enc.copy()
    mj.mj_kinematics(model, state)
    b = state.body("Ltool")
    tip = b.xpos + 0.13 * b.xmat.reshape(3, 3)[:, 2]
    dz = float(tip[2] - 0.0675)
    outcome = dict(
        location=target.tolist(),
        dz_mm=1000 * dz,
        hit=dz > 0.0015,
        q=enc.copy().tolist(),
    )
    yield from path(lo, hi, 10)
    yield from path(hi, ctrl, 15)
    yield from [ctrl] * 3
    return outcome
