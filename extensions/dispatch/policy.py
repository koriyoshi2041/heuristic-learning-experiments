"""At the restaurant, each decision sees just the clock and released tickets."""

from itertools import permutations


def solo(now, orders):
    return orders[:1]


def fifo(now, orders):
    return orders[:3]


def stops(now, batch):
    x = y = 0
    for o in batch:
        now += abs(o.x - x) + abs(o.y - y) + 1
        yield now
        x, y = o.x, o.y


def radial(o):
    return abs(o.x) + abs(o.y)


def reorder(now, orders):
    def key(batch):
        eta = list(stops(now, batch))
        return (
            sum(t > o.due for o, t in zip(batch, eta)),
            eta[-1] + radial(batch[-1]),
            sum(eta),
        )

    return min(permutations(orders[:3]), key=key)


def choose(now, orders, fair=False):
    # How much road is saved by serving this batch instead of its members separately?
    # Charge both delays on this trip and the earliest possible return for orders left behind.
    shortlist = orders[:7]

    def bill(o, t):
        if fair:
            return (
                0.2 * (t - o.release)
                + 0.6 * max(0, t - o.due)
                + 0.07 * max(0, t - o.due) ** 2
                + 12 * (t > o.due)
            )
        return 0.2 * (t - o.release) + 2.5 * max(0, t - o.due) + 15 * (t > o.due)

    def key(batch):
        eta = list(stops(now, batch))
        back = eta[-1] + radial(batch[-1])
        saved = sum(2 * radial(o) + 1 for o in batch) - (back - now)
        cost = sum(bill(o, t) for o, t in zip(batch, eta))
        cost += sum(bill(o, back + radial(o) + 1) for o in shortlist if o not in batch)
        if fair:
            return (
                cost
                - 2.9 * saved
                - 1.4 * len(batch) ** 2
                + 3 * max(0, len(orders) - 3) * (back - now) / len(batch)
            )
        return cost - 1.25 * saved

    return min(
        (
            route
            for size in range(1, min(3, len(shortlist)) + 1)
            for route in permutations(shortlist, size)
        ),
        key=key,
    )


def pool(now, orders):
    return choose(now, orders)


def fair(now, orders):
    return choose(now, orders, True)


def earliest(now, orders):
    return tuple(sorted(orders, key=lambda o: o.due)[:3])


def flow(now, orders, cap=35):
    shortlist = orders[:8]
    force = now - orders[0].release >= cap

    def score(route):
        eta = list(stops(now, route))
        duration = eta[-1] + radial(route[-1]) - now
        points = sum(
            1 + 0.8 * (t <= o.due) + 0.022 * (now - o.release)
            for t, o in zip(eta, route)
        )
        return points / (duration + 2), -sum(eta)

    return max(
        (
            r
            for n in range(1, min(3, len(shortlist)) + 1)
            for r in permutations(shortlist, n)
            if not force or orders[0] in r
        ),
        key=score,
    )


versions = [solo, fifo, earliest, reorder, pool, fair, flow]
final = flow
