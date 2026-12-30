"""Select a pen-spinning program once, after one common cycle of motion."""

import csv
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
PROGRAMS = json.loads((ROOT / "programs.json").read_text())


def rows(name):
    with (ROOT / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def utility():
    """Each motion has a separate score in each of five calibration conditions."""
    cells = {(name, i): [] for name in PROGRAMS for i in range(5)}
    for row in rows("calibration"):
        value = 0.95 * int(row["ok"]) + 0.05 * float(row["quality"]) / 1.75
        cells[row["name"], int(row["station"])].append(value)
    assert all(len(values) == 10 for values in cells.values())
    return {
        name: np.array([np.mean(cells[name, i]) for i in range(5)]) for name in PROGRAMS
    }


def predict(joints, empty, seed):
    """Take two 48 x 22 joint traces in radians, with and without the pen, at the same phase."""
    reader = json.loads((ROOT / "reader.json").read_text())
    residual = np.asarray(joints) - np.asarray(empty)
    if residual.shape != (48, 22):
        raise ValueError("Expected 48 readings per joint")
    noise = np.random.default_rng(seed + 6700012).normal(0, 0.0015, residual.shape)
    z = np.arcsinh((residual + noise)[9:] / 0.003)
    features = np.concatenate(
        [
            f
            for part in (z, *np.array_split(z, 3))
            for f in (
                part.mean(0),
                np.abs(part).mean(0),
                np.abs(np.diff(part, axis=0)).mean(0),
            )
        ]
    )
    z = np.clip((features - reader["mu"]) / reader["sd"], -5, 5)
    scores = np.einsum("i,ij->j", z, reader["W"])
    p = np.exp(reader["beta"] * (scores - scores.max()))
    return p / p.sum()


def choose(probabilities, values):
    return max(
        values, key=lambda name: round(float(np.sum(probabilities * values[name])), 10)
    )


def poses(base, phase, name, seed, mode="keep", n=3000):
    """Apply our controller to a caller-supplied 8 x 22 table of reference poses."""
    base = np.asarray(base, dtype=float)
    if base.shape != (8, 22):
        raise ValueError("Expected 8 poses with 22 joints")
    rule = PROGRAMS[name]
    d, sm, b = rule["d"], rule["sm"], np.asarray(rule["b"])
    if mode == "erase":
        b = np.zeros_like(b)
    elif mode == "redraw":
        x = np.random.default_rng(1905244 + seed).normal(size=22)
        x *= np.mean(b * b) ** 0.5 / np.mean(x * x) ** 0.5
        b = x / max(1.0, np.mean(x * x) ** 0.5 / 0.028)
    elif mode != "keep":
        raise ValueError(mode)
    u = base[((phase + np.arange(n)) % 48) // 6]
    if n > 48:
        idx = ((phase * d // 6 + np.arange(n - 48)) // d) % 8
        u[48:] = base[idx] + b
        if sm:
            u[48:] = (1 - sm) * u[48:] + sm * u[47:-1]
    return u
