"""Summaries of public telemetry only. No seed, fault flag or unobserved scene data."""

import numpy as np


def response(action, vel, axis=2):
    if len(vel) < 32:
        return 0.0
    acc = np.diff(np.asarray(vel)[:32, axis])[9:31]
    a = np.asarray(action)[:, 3]

    def rho(x, y):
        x = x - x.mean()
        y = y - y.mean()
        return float(x @ y) / max(float(np.linalg.norm(x) * np.linalg.norm(y)), 1.0e-10)

    return rho(a[2:24], acc) - rho(a[6:28], acc)


def evidence(pos, seen, coordinates):
    nom = coordinates[0, :, :2]
    ids = np.where(seen.any(axis=0))[0]
    if len(ids) == 0:
        return 0.0
    at = seen.argmax(axis=0)[ids]
    loc = pos[at, :2]
    reported = coordinates[at, ids, :2]

    def err(x):
        return np.abs(np.linalg.norm(x - loc, axis=1) - 0.7)

    return float((err(reported) - err(2 * nom[ids] - reported)).mean())


def votes(before, now, reported, nominal):
    # A first detection must be out of range in the previous observation.
    def violation(x):
        d0 = np.linalg.norm(x[:2] - before[:2])
        d1 = np.linalg.norm(x[:2] - now[:2])
        return float(max(0.0, 0.70 - d0) + max(0.0, d1 - 0.70))

    return violation(reported) - violation(2 * nominal - reported)


def extract(f):
    pos, vel, act, ref, seen, gates, posts, obs_seen, passed = [
        f[k] for k in "pos vel action target seen gates obs_pos obs_seen passed".split()
    ]
    error = abs(pos - ref)
    v = 0.0
    for i in np.where(seen.any(axis=0))[0]:
        k = seen[:, i].argmax()
        if k > 0:
            v += votes(pos[k - 1], pos[k], gates[k, i], gates[0, i])
    return dict(
        passed=int(passed[-1]),
        seconds=len(act) / 50,
        xy=float(error[:, :2].mean()),
        z=float(error[:, 2].mean()),
        sat=float((np.abs(act[:, :2]) >= 0.5499).mean()),
        pole=evidence(pos, obs_seen, posts),
        lateral=response(act, vel, 0),
        g=evidence(pos, seen, gates),
        d=response(act, vel),
        ok=int(passed[-1] == 5),
        crossvote=v,
        early_z=float(error[20:35, 2].mean()) if len(error) > 20 else 0.0,
    )
