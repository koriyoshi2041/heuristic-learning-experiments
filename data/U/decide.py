"""Frozen readouts. A row is an A-flight feature dictionary, y is the matched success table."""

from pathlib import Path
import numpy as np

ACTIONS = "AGT"
CORE = ("passed", "seconds", "xy", "z", "sat", "pole", "lateral", "g", "d")
SETS = dict(
    binary=("ok",),
    score=("passed", "seconds"),
    all=CORE,
    gate=("g",),
    delay=("d",),
    focus=("g", "d"),
    wrong=("pole", "lateral"),
    score_focus=("passed", "seconds", "g", "d"),
    weighted=CORE,
)


def designated(sources):
    # Old first-gate probe specified without observing a new trial or outcome.
    def criterion(path):
        with np.load(path) as f:
            t = f["seen"][:, 0].argmax()
            xy = f["pos"][t, :2]
            reported = f["gates_pos"][0, :2]
            return abs(np.linalg.norm(2 * np.array([0.5, 0.25]) - reported - xy) - 0.7)

    return int(max(sources, key=criterion).stem.split("-")[-1])


def tree(x, y, depth=2):
    order = np.arange(len(x))

    def grow(ids, k):
        wins = y[ids].sum(0)
        gain = wins.max()
        best = None
        if k > 0:
            for j in range(x.shape[1]):
                vals = np.unique(x[ids, j])
                for th in (vals[:-1] + vals[1:]) / 2:
                    left = ids[x[ids, j] <= th]
                    right = ids[x[ids, j] > th]
                    if min(len(left), len(right)) < 2:
                        continue
                    val = y[left].sum(0).max() + y[right].sum(0).max()
                    if val > gain:
                        gain = val
                        best = (j, th, left, right)
        if best is None:
            return ACTIONS[wins.argmax()]
        j, th, left, right = best
        return j, th, grow(left, k - 1), grow(right, k - 1)

    return grow(order, depth)


def apply(node, row):
    while type(node) != str:
        j, th, l, r = node
        node = l if row[j] <= th else r
    return node


class Reader:
    def __init__(self, archive, y):
        self.y = np.asarray(y)
        self.cache = {}
        for name, cols in SETS.items():
            x = np.array([[r[c] for c in cols] for r in archive], float)
            w = 1 / np.maximum(x.std(0), 1.0e-8)
            if name == "weighted":
                w[-2:] *= 3
            self.cache[name] = (x, w, tree(x, self.y))
        self.winner = ACTIONS[self.y.sum(0).argmax()]

    def nearest(self, name, *rows):
        cols = SETS[name]
        x, w, _ = self.cache[name]
        query = np.array([[r[c] for c in cols] for r in rows], float)
        dist = (((query[:, None] - x) * w) ** 2).sum(2).mean(0)
        ids = np.argsort(dist, kind="stable")[:3]
        return ACTIONS[self.y[ids].sum(0).argmax()]

    def single(self, r):
        choices = {k: self.nearest(k, r) for k in SETS}
        for k in ("all", "score"):
            choices["tree_" + k] = apply(self.cache[k][2], [r[c] for c in SETS[k]])
        choices["physics"] = (
            "T" if r["d"] > 0 else ("G" if r["crossvote"] > 1.0e-6 else "A")
        )
        choices["simple"] = "T" if r["early_z"] > 0.065 else ("A" if r["ok"] else "G")
        choices["winner"] = self.winner
        return choices
