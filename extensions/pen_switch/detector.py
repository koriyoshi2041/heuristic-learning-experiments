from pathlib import Path
import numpy as np


def phi(j):
    x = np.arcsinh((j[48:] - j[:-48]) / 0.003)
    return np.concatenate([x, abs(x)], 1)


def alarm(j, phase, params):
    w, h, b = params
    vec = phi(j[48 - h :])
    score = (vec * w[(phase + np.arange(-h, 0)) % 48]).sum() / h
    return score > b


def readparams():
    with np.load(Path(__file__).with_name("weights.npz"), allow_pickle=False) as p:
        return p["w"], int(p["h"]), float(p["b"])
