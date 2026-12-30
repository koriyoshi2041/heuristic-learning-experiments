"""One current Gymnasium observation per decision. All gains are fixed."""


# CartPole: positive score pushes the cart right, otherwise left.
def lean(o):
    return int(o[2] > 0)


def brake(o):
    return int(o[2] + 0.25 * o[3] > 0)


def center(o):
    x, v, tilt, spin = o
    return int(tilt + 0.25 * spin + 0.08 * x + 0.15 * v > 0)


def slight(o):
    x, v, tilt, spin = o
    return int(tilt + 0.4 * spin + 0.01 * x + 0.05 * v > 0)


# Acrobot: positive score applies positive elbow torque (action 2).
def push(o):
    return 2 * int(o[-1] > 0)


def swing(o):
    *_, shoulder, elbow = o
    return 2 * int(elbow - 2 * shoulder > 0)


def anticipate(o):
    _, sine, _, _, shoulder, elbow = o
    return 2 * int(elbow - 2 * shoulder + 4 * sine > 0)
