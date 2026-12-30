"""Online selection between a tap followed by re-aiming (T) and a single stroke (S)."""


def group(cell, cue):
    if cue == "pooled":
        return 0
    if cue == "angle":
        return cell // 8
    if cue == "side":
        return cell % 2
    if cue == "length":
        return cell // 2 % 2
    raise ValueError(cue)


def region(a, length, sign):
    return (
        4 * ((a >= 0.20) + (a >= 0.38) + (a >= 0.416))
        + 2 * (length >= 0.73)
        + int(sign > 0)
    )


class Learner:
    def __init__(self, cue):
        self.cue = cue
        self.counts = [[0, 0, 0, 0] for _ in range(2)]

    def observe(self, cell, stroke, success):
        counts = self.counts[group(cell, self.cue)]
        counts[stroke] += 1
        counts[2 + stroke] += success

    def choose(self, cell):
        n_t, n_s, y_t, y_s = self.counts[group(cell, self.cue)]
        # One prior win and loss per stroke. Keep T in a tie.
        return int((y_s + 1) * (n_t + 2) > (y_t + 1) * (n_s + 2))
