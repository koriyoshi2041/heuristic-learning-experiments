import numpy as np, mujoco as mj
from math import cos, sin, pi, atan2
from scipy.spatial.transform import Rotation

HOME = np.array(
    [
        -0.2024,
        0.9242,
        -0.5007,
        0.1779,
        0.6717,
        -0.3098,
        0.034,
        0.034,
        0.2024,
        0.9242,
        -0.5007,
        -0.1779,
        0.6717,
        0.3098,
        0.034,
        0.034,
    ]
)


def ik(m, side, p, R, q=None):
    """side=0 for left, 1 for right. p world xyz; R site xmat, local z toward tip, y jaws. 6 angles."""
    i = 8 * side
    s = slice(i, i + 6)
    d = mj.MjData(m)
    d.qpos[s] = HOME[s] if q is None else q
    b = d.body("LR"[side] + "tool")
    J = np.zeros((6, m.nv))
    lo, hi = m.jnt_range[s].T
    for _ in range(36):
        mj.mj_kinematics(m, d)
        A = b.xmat.reshape(3, 3)
        x = b.xpos + 0.13 * A[:, 2]
        e = np.r_[p - x, Rotation.from_matrix(R @ A.T).as_rotvec()]
        if e @ e < 1.0e-15:
            break
        mj.mj_comPos(m, d)
        mj.mj_jac(m, d, J[:3], J[3:], x, b.id)
        j = J[:, s]
        u = np.linalg.solve(j.T @ j + np.eye(6) * 1e-5, j.T @ e)
        d.qpos[s] = np.clip(d.qpos[s] + u / max(1, np.max(abs(u)) / 0.4), lo, hi)
    return d.qpos[s].copy()


def letters(m, d, once=False):
    a = d.ctrl.copy()
    while True:
        done = True
        for i, name in enumerate("JEPA"):
            b = d.body(name)
            t = atan2(b.xmat[3], b.xmat[0])
            g = np.array([0.089 * (i - 1.5), -0.092, 0.012])
            if np.linalg.norm(b.xpos - g) < 0.014 and abs(t) < 0.22:
                continue
            done = False
            for _ in range(5):
                yield a
            t = atan2(b.xmat[3], b.xmat[0])
            side = i // 2
            k = side * 8
            offset = np.array([[19, 6], [-19, 17], [-18, -18], [-19.7, -25]][i]) * 0.001

            def aim(p, t, z):
                M = np.array([[cos(t), -sin(t)], [sin(t), cos(t)]])
                x, y = p[:2] + M @ offset
                w = t - pi / 2 - (0.318 if i == 3 else 0)
                return ik(
                    m,
                    side,
                    [x, y, z],
                    np.array([[cos(w), sin(w), 0], [sin(w), -cos(w), 0], [0, 0, -1.0]]),
                )

            def move(q, h, n):
                start = a.copy()
                end = a.copy()
                end[k : k + 8] = [*q, h, h]
                n = max(n, int(max(abs(end - start)) * 11) + 1)
                for r in range(1, n + 1):
                    yield start + (end - start) * (0.5 - 0.5 * cos(r * pi / n))
                a[:] = end
                for _ in range(3):
                    yield a

            if b.xmat[8] < 0.6:
                normal = b.xmat[2::3].copy()
                point = b.xpos + b.xmat.reshape(3, 3) @ [0.019, -0.02, 0]
                for dx, z, n in [
                    (0.038, 0.084, 17),
                    (0.038, 0.045, 7),
                    (-0.038, 0.045, 7),
                    (-0.035, 0.09, 10),
                ]:
                    x, y, _ = point + dx * normal
                    yield from move(
                        ik(m, side, [x, y, z], [[0, -1, 0], [-1, 0, 0], [0, 0, -1]]),
                        0.001,
                        n,
                    )
                continue
            h = 0.011 if i == 3 else 0.013
            p = b.xpos.copy()
            up = aim(p, t, 0.069)
            grip = aim(p, t, 0.012)
            above = aim(g, 0, 0.069)
            down = aim(g, 0, 0.014)
            yield from move(up, h, 18)
            # Reacquire the displaced letter before starting a different one.
            if np.linalg.norm(b.xpos - p) > 0.004:
                break
            for args in [
                (grip, h, 10),
                (grip, 0.002, 6),
                (up, 0.002, 12),
                (above, 0.002, 25),
                (down, 0.002, 12),
                (down, h, 6),
                (above, h, 10),
            ]:
                yield from move(*args)
            if i == 1:
                yield from move(HOME[:6], 0.027, 19)
        if once:
            return
        if done:
            for _ in range(5):
                yield a


def cube(m, d):
    b = d.body("cube")
    a = d.ctrl.copy()
    home = a.copy()

    def pick(z):
        r = b.xmat.reshape(3, 3)
        x, y, _ = b.xpos - 0.013 * r[:, 0]
        return ik(m, 0, [x, y, z], r * [1, -1, -1], [-0.7, 1.8, -1.2, 0, 1, -2])

    T = (-0.2555, 1.6546, -0.9174, -0.9083, 0.9427, -1.2596)
    P = (0.1535, 1.6027, -0.9517, 1.0135, 1.1154, -1.947)
    Q = (0.2689, 1.6744, -0.9193, 1.106, 0.9824, -1.9983)
    S = (*Q[:5], -0.4275)

    def move(i, q, n, w):
        u = a.copy()
        u[i : i + 8] = [*q, w, w]
        for t in np.linspace(0, 1, n):
            yield a + (u - a) * t * t * (3 - 2 * t)
        a[:] = u
        for _ in range(5):
            yield a

    o = 0.044
    g = 0.022
    yield from move(0, pick(0.085), 38, o)
    h = pick(0.085)
    l = pick(0.0315)
    for args in [
        (0, h, 12, o),
        (0, l, 16, o),
        (0, l, 8, g),
        (0, h, 18, g),
        (0, T, 30, g),
        (8, P, 38, o),
        (8, Q, 15, o),
        (8, Q, 8, g),
        (8, S, 34, g),
        (8, S, 8, o),
        (8, (*P[:5], -0.3762), 15, o),
        (8, home[8:14], 32, o),
        (0, h, 38, g),
        (0, l, 18, g),
        (0, l, 8, o),
        (0, h, 20, o),
        (0, home[:6], 38, o),
    ]:
        yield from move(*args)
    while True:
        yield a


def ear(m, d):
    out = d.ctrl.copy()

    def go(q, g, n=16, side=1):
        s = slice(8 * side, 8 * side + 8)
        start = out[s].copy()
        end = np.r_[q, g, g]
        n = max(n, int(np.max(abs(end - start)) / 0.14) + 1)
        for u in np.arange(1, n + 1) / n:
            out[s] = start + (end - start) * u * u * (3 - 2 * u)
            yield out.copy()

    def ry(a):
        return Rotation.from_euler("y", a).as_matrix()

    def rz(a):
        return Rotation.from_euler("z", a).as_matrix()

    C = d.body("case").xpos.copy()
    H = ry(-0.72) @ np.diag([1, -1, -1])

    def block(y, z, n):
        return go(ik(m, 0, C + [-0.038, y, z], H), 0.0005, n, 0)

    yield from block(0.006, 0.088, 18)
    yield from block(0.017, 0.088, 6)
    b = d.body("ear")

    def target():
        P = b.xpos + 0.005 * b.xmat[::3]
        P[2] = 0.0103
        return P, rz(np.arctan2(-b.xmat[3], -b.xmat[0]))

    P, U = target()
    if P[0] - C[0] < 0.147:
        # Free some space so the wrist cannot strike the lid.
        # Tilt the wrist away from the lid when there is very little clearance.
        A = U @ np.diag([-1, 1, -1]) @ ry(0.2 * (P[0] - C[0] < 0.11))
        for p, g, n in [
            (P + [0, 0, 0.05], 0.017, 21),
            (P, 0.017, 14),
            (P, 0.005, 8),
            (P + [0, 0, 0.03], 0.005, 11),
            ([0.169, -0.057, 0.040], 0.005, 17),
            ([0.169, -0.057, 0.011], 0.005, 12),
            ([0.169, -0.057, 0.011], 0.017, 8),
            ([0.169, -0.057, 0.073], 0.017, 18),
        ]:
            yield from go(ik(m, 1, p, A), g, n)
        P, U = target()
    R = U @ np.diag([1, -1, -1]) @ ry(0.46)
    q1 = ik(m, 1, P + [0, 0, 0.070], R)
    q2 = ik(m, 1, P, R, q1)
    yield from go(q1, 0.017, 25)
    yield from go(q2, 0.017, 18)
    yield from go(q2, 0.005, 8)
    yield from go(q1, 0.005, 21)
    yaw = 2.38
    F = rz(yaw) @ ry(np.pi / 2 + 0.46)
    # position relative to the observed grasp
    b = d.body("ear")
    S = d.site("R")
    rel = S.xmat.reshape(3, 3).T @ (b.xpos - S.xpos)
    direction = F @ S.xmat.reshape(3, 3).T @ b.xmat.reshape(3, 3)
    goal = (
        C
        + [-0.0155, 0, 0.0347]
        + 0.004 * direction[:, 2]
        + 0.014 * direction[:, 0] * [1, 1, 0]
    )
    point = goal - F @ rel
    q3 = ik(m, 1, point + [0, 0, 0.08], F, [0.8, 1.7, -0.45, 0, -0.4, 0])
    q4 = ik(m, 1, point, F, q3)
    yield from go((q1 + q3) / 2 - [0, 0.37, 0, 0, 0, 0], 0.005, 30)
    yield from go(q3, 0.005, 30)
    for dz, n in [(0.023, 18), (0.007, 7), (0.0, 7)]:
        yield from go(ik(m, 1, point + [0, 0, dz], F, q4), 0.005, n)
    yield from go(q4, 0.005, 4)
    yield from go(q4, 0.011, 9)
    yield from go(q3, 0.011, 26)
    yield from go(HOME[8:14], 0.025, 28)
    yield from block(0.010, 0.142, 14)
    yield from go(HOME[:6], 0.02, 20, 0)
    # Close by sliding a relaxed fingertip over the upper rim.
    G = Rotation.from_euler("x", 0.34).as_matrix() @ np.array(
        [[0, -1, 0], [-1, 0, 0], [0, 0, -1]]
    )
    # Only push the lid when it has actually opened. Keep watching after release.
    while True:
        if d.body("lid").xmat[8] < 0.1:
            yield out.copy()
            continue
        for y, z, n in [
            (0.065, 0.14, 24),
            (0.052, 0.082, 16),
            (-0.002, 0.082, 18),
            (-0.009, 0.057, 10),
            (-0.010, 0.13, 20),
        ]:
            yield from go(ik(m, 0, C + [0.005, y, z], G), 0.001, n, 0)
        yield from go(HOME[:6], 0.03, 23, 0)


"""Dual PiPER whiteboard markers. No demonstration trajectory or test input."""


def markers(m, d):
    a = d.ctrl.copy()
    for i, name in enumerate(("pen", "red")):
        s = slice(8 * i, 8 * i + 8)

        def move(q, w, n):
            start = a[s].copy()
            end = np.r_[q, w, w]
            for t in np.arange(1, n + 1) / n:
                a[s] = start + (end - start) * t * t * (3 - 2 * t)
                yield a.copy()

        def config(p, v, t, q=None):
            x, y = v[:2] / np.linalg.norm(v[:2])
            b = np.array([-y, x, 0])
            z = np.array([x * np.sin(t), y * np.sin(t), -np.cos(t)])
            return ik(m, i, p, np.array([np.cross(b, z), b, z]).T, q)

        side = 1 - 2 * i
        b = d.body(name)
        # Recenter over a marker moved on the table. Check the lift before transport.
        for attempt in range(2):
            for height, frames in ((0.0558, 32), (0.040, 6), (0.0108, 8)):
                v = b.xmat[::3].copy()
                p = b.xpos + 0.049 * v
                p[2] = height
                down = config(p, v, -0.28)
                yield from move(down, 0.026, frames)
            yield from move(down, 0.001, 9)
            lift = config(p + [0, 0, 0.045], v, -0.28)
            yield from move(lift, 0.001, 16)
            if b.xpos[2] > 0.03:
                break
        wp = np.array([-0.114 * side, 0.0, 0.180])
        base = d.body("LR"[i] + "base").xpos
        midway = config(wp, wp - base, 0.42)
        yield from move(midway, 0.001, 44)
        cup = d.body("cup").xpos.copy()
        goal = cup + [-side * 0.014, side * 0.004, 0.24]
        ray = goal - base
        q = config(
            goal,
            ray,
            np.pi / 2 - 0.28,
            np.array([-0.68 * side, 1.30, -0.5, 0, -0.6, 0]),
        )
        yield from move(q, 0.001, 44)
        for z in np.linspace(0.24, 0.135, 31)[1:]:
            goal[2] = z
            q = config(goal, ray, np.pi / 2 - 0.28, q)
            yield from move(q, 0.001, 1)
        yield from move(q, 0.018, 12)
        for t in np.arange(1, 21) / 20:
            q = config(
                goal - t * np.r_[0.04 * ray[:2] / np.linalg.norm(ray[:2]), -0.03],
                ray,
                np.pi / 2 - 0.28,
                q,
            )
            yield from move(q, 0.019, 1)
        yield from move(midway, 0.024, 30)
        yield from move(HOME[i * 8 : i * 8 + 6], 0.034, 25)
    while True:
        yield a.copy()


def play(task, m, d):
    return dict(jepa=letters, pen=markers, airpods=ear, cube=cube)[task](m, d)

# Same initial arm positions as the compact policy.
h = HOME
