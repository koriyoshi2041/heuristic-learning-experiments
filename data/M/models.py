"""Inference uses only old costs, learned keys and feedback actually supplied."""
from math import comb
import numpy as np

ETA = np.log(.85 / .15)
J = np.arange(16)
COMB = np.array([[comb(n, k) for k in range(17)] for n in range(17)], dtype=float)


def sigmoid(v):
    return 1. / (1. + np.exp(-v))


def logged_average(a, b):
    return np.logaddexp(a, b) - np.log(2.)


def constrained(logit, region):
    """Uniform prior on half the region being positive. Return log Z and P(+).
    Odd sizes average floor and ceiling equally. Z averages exp(logit @ z).
    Reverse the polynomial recurrence to obtain all inclusion probabilities.
    """
    n = region.sum(1)
    left, right = n // 2, (n + 1) // 2
    idx = np.arange(len(logit))
    end = np.zeros((len(logit), 17))
    for k in (left, right):
        end[idx, k] += .5 / COMB[n, k]
    weight = np.exp(logit) * region
    coeff = np.zeros((17, len(logit), 17))
    coeff[0, :, 0] = 1.
    for x in J:
        coeff[x+1] = coeff[x]
        coeff[x+1, :, 1:] += coeff[x, :, :-1] * weight[:, x, None]
    norm = (end * coeff[-1]).sum(1)
    adjoint = end / norm[:, None]
    p = np.empty_like(logit, dtype=float)
    for x in J[::-1]:
        p[:, x] = weight[:, x] * (adjoint[:, 1:] * coeff[x, :, :-1]).sum(1)
        adjoint[:, :-1] += adjoint[:, 1:] * weight[:, x, None]
    return np.log(norm), p


def sufficient(x, y):
    gaps = np.zeros((len(x), 16), dtype=np.int16)
    np.add.at(gaps, (np.arange(len(x))[:, None], x), 2 * y.astype(int) - 1)
    return gaps


def estimate_prior(old, key):
    # Orient old stations by a majority vote against the Ward grouping, excluding
    # the target item. Opposite sites form a single effective winner observation.
    z = np.sign(old[:, :, :, 0] - old[:, :, :, 1])
    alignment = z * (2 * key[:, None, :] - 1)
    votes = np.sign(alignment.sum(2, keepdims=True) - alignment)
    return .5 * ETA * (z * votes).sum(1)


class Belief:
    """Two directions of the reusable rule vs a locally learned replacement."""
    def __init__(self, old, key, source='ward', replacement='independent'):
        self.key = key
        self.source = source
        self.replacement = replacement
        self.all = np.ones_like(key, dtype=bool)
        if source == 'soft':
            self.logit = estimate_prior(old, key)
            self.logz, self.prob = constrained(self.logit, self.all)
        elif source != 'ward':
            raise ValueError(source)

    def components(self, gap):
        # Common likelihood for all-negative latent labels cancels.
        obs = ETA * gap
        if self.source == 'ward':
            a = (obs * self.key).sum(1)
            b = obs.sum(1) - a
            pa = self.key
            pb = 1 - self.key
        else:
            a, pa = constrained(self.logit + obs, self.all)
            b, pb = constrained(-self.logit + obs, self.all)
            a -= self.logz
            b -= self.logz - self.logit.sum(1)
        if self.replacement == 'independent':
            c = (np.logaddexp(obs, 0.) - np.log(2.)).sum(1)
            pc = sigmoid(obs)
        elif self.replacement == 'split':
            l, pl = constrained(obs, self.key == 0)
            r, pr = constrained(obs, self.key == 1)
            c, pc = l + r, pl + pr
        elif self.replacement == 'balanced':
            c, pc = constrained(obs, self.all)
        else:
            raise ValueError(self.replacement)
        direction = sigmoid(a - b)[:, None]
        likely = direction * pa + (1. - direction) * pb
        return logged_average(a, b) - c, likely, pc

    @staticmethod
    def predict(components, rho=2/3):
        logbf, likely, local = components
        trust = sigmoid(logbf + np.log(rho / (1 - rho)))[:, None]
        return .15 + .70 * (trust * likely + (1 - trust) * local), trust[:, 0]


def learn_sensor(old):
    """For each action fit one threshold on old paired costs only."""
    out = []
    y = old[:, :, :, 0] > old[:, :, :, 1]
    idx = np.arange(len(y))[:, None]
    for a in (0, 1):
        cost = old[:, :, :, a].reshape(len(y), -1)
        delta = np.zeros((len(y), 129), int)
        np.add.at(delta, (idx, cost), np.where(y.reshape(cost.shape), -1, 1))
        out.append(np.argmin(delta.cumsum(1), axis=1))
    return np.stack(out, axis=1)
