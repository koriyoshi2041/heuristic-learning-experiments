"""Apply offsets to an external 8 by 22 gesture table. The table is supplied by the caller."""

import numpy as np


def library():
    g = np.random.default_rng(994455)
    libs = {}
    for i in range(16):
        delta = g.normal(size=(8, 22))
        if i % 2:
            delta = np.repeat(delta[:1], 8, axis=0)
        libs["v%02d" % i] = delta * (0.014 / np.sqrt(np.mean(delta**2)))
    return libs


LIB = library()


def moves(old, name, a, n):
    if name == "orig":
        return old[((a + np.arange(n)) % 48) // 6]
    t = np.arange(n)
    idx = (a + np.where(t < 48, t, 48 + (t - 48) * 6 // 7)) % 48 // 6
    out = old[idx]
    if name == "smooth":
        out[48:] = (out[48:] + out[47:-1]) * 0.5
    elif name != "slow":
        out[48:] += LIB[name][idx[48:]]
    return out


def splice(old, a, x, T, mode):
    idx = (((a + x) % 48 + np.arange(T - x) * 6 // 7) % 48) // 6
    return old[idx] + (LIB["v15"][idx] if mode == "react" else 0.0)
