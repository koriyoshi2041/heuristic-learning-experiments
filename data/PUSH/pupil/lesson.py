"""FetchPush-v4. Columns x, y, dx, dy, L with unit direction dx, dy."""
import numpy as np

def group(X):
    x, y, dx, dy, L = np.asarray(X, dtype=float).T
    return ((np.minimum(abs(dx), abs(dy))) > 0.52158533204461).astype(np.int64)

def old(X):
    return np.array([1, 0], dtype=np.int64)[group(X)]
