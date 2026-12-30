"""Relative coordinates. Only consume the default 7x7 view, direction and mission."""

from minigrid.core.constants import COLOR_TO_IDX, OBJECT_TO_IDX

D = (1, 1j, -1, -1j)


class Explorer:
    def __init__(self, v):
        self.v = v
        self.at = 0j
        self.world = {0j: (1, 0, 0)}
        self.free = {0j}
        self.steps = []
        self.label = ""
        self.seen = set()
        self.bag = (1, 0, 0)
        self.plan_count = 0

    def observe(self, o):
        self.face = D[o["direction"]]
        self.bag = tuple(map(int, o["image"][3, 6]))
        self.visible = set()
        for i, row in enumerate(o["image"]):
            for j, cell in enumerate(row):
                if not cell[0] or (i == 3 and j == 6):
                    continue
                p = self.at + self.face * ((6 - j) + (i - 3) * 1j)
                kind, c, s = self.world[p] = tuple(map(int, cell))
                if kind in (1, 3, 8) or kind == 4 and s == 0:
                    self.free.add(p)
                else:
                    self.free.discard(p)
                self.visible.add(p)
        if self.v >= 5 and self.steps and self.label == "look":
            # The route is for discovery. Stop walking there once we can see it.
            if self.frontier in self.world or any(
                self.world[z][0] == 8 for z in self.visible
            ):
                self.steps = []
        self.mission = o["mission"]
        w = self.mission.split()
        self.goal = (
            (OBJECT_TO_IDX[w[-1]], COLOR_TO_IDX[w[-2]])
            if "pick up" in self.mission
            else (8, 1)
        )

    def move(self):
        if not self.steps:
            self.plan_count += 1
            self.steps = self.plan()
        if not self.steps:
            return None
        action = self.steps.pop(0)
        if action == 2:
            self.at += self.face
        return action

    def routes(self):
        # Shortest sequence of forward / turn actions to face each tile
        q = [(self.at, self.face, [])]
        done = {(self.at, self.face)}
        route = {}
        for p, d, path in q:
            f = p + d
            route.setdefault(f, path)
            for np, nd, a in [(f, d, 2), (p, d * 1j, 1), (p, d * -1j, 0)]:
                if np in self.free and (np, nd) not in done:
                    q.append((np, nd, path + [a]))
                    done.add((np, nd))
        return route

    def plan(self):
        r = self.routes()
        known = self.world
        bag = self.bag
        choices = []

        def want(p, a, cost, label):
            path = r[p] + [a]
            choices.append((cost + len(path), len(choices), path, label))

        locks = {c for p, (k, c, s) in known.items() if k == 4 and s == 2}
        reachable_locks = {
            c for p, (k, c, s) in known.items() if p in r and k == 4 and s == 2
        }
        drops = []
        for p, path in r.items():
            k, c, s = known.get(p, (0, 0, 0))
            if k == 0:
                if path:
                    choices.append((len(path) + 15, len(choices), path, "look"))
            elif k == 1:
                drops.append(p)
            elif (k, c) == self.goal or k == 8:
                want(p, 2 if k == 8 else 3, -100, "goal")
            elif k == 4:
                if s == 1:
                    want(p, 5, 9, "open door")
                elif s == 2 and bag[:2] == (5, c):
                    # Once holding the matching key, finish the trip even if a
                    # nearer obstacle becomes visible in another room.
                    want(p, 5, -90 if self.v >= 7 else -30, "unlock")
            elif k == 7:
                want(p, 5, 3, "open box")
            elif (
                k == 5
                and bag[0] == 1
                and (c in locks or not locks)
                and (p not in self.seen or self.v >= 3 and c in reachable_locks)
            ):
                want(
                    p, 3, -18 if self.v >= 3 and c in reachable_locks else 4, "take key"
                )
            elif k == 6 and any(known.get(p + d, (0,))[0] == 4 for d in D):
                want(p, 3, 1, "unblock")
        if self.v >= 4 and not choices and bag[0] == 1:
            for z in r:
                if known.get(z, (0,))[0] in (5, 6):
                    cost = (
                        -40 if self.v >= 6 and any(z + d not in known for d in D) else 0
                    )
                    want(z, 3, cost, "clear blocked passage")
        if self.v and bag[0] != 1 and (not choices or bag[0] == 6):
            choices = [(-200, 0, [3], "free hand")]
        if not choices:
            return []
        _, _, path, self.label = min(choices)
        if self.v >= 5 and self.label == "look":
            self.frontier = next(p for p in r if r[p] is path)
        if bag[0] != 1 and (path[-1] == 3 or bag[0] == 6):
            self.label = "put down"
            if not drops:
                return []
            p = drops[0]
            if self.v >= 1:
                # Do not return an object to the spot we just cleared.
                p = next((q for q in drops if q != self.at + self.face), p)
            if self.v >= 2:
                # Avoid blocking the door we need. Keep reachable cells connected.
                frontier = set(r)

                def safe(q):
                    if self.v >= 4 and q == self.at:
                        return False
                    if any(known.get(q + d, (0,))[0] == 4 for d in D):
                        return False
                    region = [self.at]
                    seen = {self.at, q}
                    for z in region:
                        for d in D:
                            n = z + d
                            if n in self.free and n not in seen:
                                region.append(n)
                                seen.add(n)
                    if self.v >= 4 and not all(
                        any(z + d in seen and z + d != q for d in D)
                        for z in frontier
                        if known.get(z, (0,))[0] in (0, 5, 6, 7)
                    ):
                        return False
                    return all(z in seen for z in self.free if z in frontier)

                p = next((q for q in drops if safe(q)), p)
            self.seen.add(p)
            return r[p] + [4]
        return path
