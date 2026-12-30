if __package__:
    from .door import finger
else:
    from door import finger


class Hammer:
    def __init__(self, mode="feedback"):
        self.mode = mode

    def __call__(self, o, t):
        nail = o[-4:-1]
        if t < 25:
            ax = 0.14
            ay = 0
            wr = [0.5, 0.3]
            curl = [-0.45, -0.4, -0.3]
            thumb = [0.6, -0.5, 0, 0, 0]
        elif t < 60:
            ax = 0.13
            ay = 0
            wr = [0.5, 0.45]
            curl = [1, 1, 1]
            thumb = [1, 0.8, 0, 0, -1]
        else:
            # Swing in the nail plane. Positive pitch moves the hand down.
            ax = -0.065 if self.mode == "fixed" else -0.061 - (nail[2] - 0.17)
            ay = -0.096 if t < 88 else -0.3
            wr = [-1, 0]
            curl = [1, 1, 1]
            thumb = [1, 0.8, 0, 0, -1]
        return [(ax + 0.075) / 0.325, ay / 0.3, *wr, *finger(curl, thumb)]
