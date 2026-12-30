"""Decide once after 0.96 s of shared motion."""

import numpy as np


def residual(readings, empty):
    """Joint angles in radians. The caller supplies sensor noise and phase-matched calibration."""
    q = np.asarray(readings)
    ref = np.asarray(empty)
    if q.shape != ref.shape or q.shape != (48, 22):
        raise ValueError("Expected two 48 x 22 angle sequences")
    return float(np.median(np.abs(q[10:] - ref[10:])))


def choose(median):
    return int(median < 0.00250)


def schedule(cycle, median):
    """Turn 48 reference commands into a 60-second sequence at 50 Hz."""
    cycle = np.asarray(cycle, dtype=float)
    if cycle.shape != (48, 22):
        raise ValueError("Expected a 48 x 22 reference cycle")
    slow = cycle[(np.arange(3000 - 48) * 6 // 7) % 48]
    if choose(median):
        slow = 0.5 * (slow + np.vstack([cycle[-1], slow[:-1]]))
    return np.vstack([cycle, slow])
