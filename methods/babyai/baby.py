"""Run the English missions in BabyAI using only standard egocentric observations."""

from explore import Explorer, D, COLOR_TO_IDX, OBJECT_TO_IDX
import re


def describe(text):
    words = text.split()
    kind = next(OBJECT_TO_IDX[w] for w in words if w in ("ball", "key", "box", "door"))
    c = next((COLOR_TO_IDX[w] for w in words if w in COLOR_TO_IDX), None)
    side = next((w for w in words if w in ("front", "behind", "right", "left")), None)
    return kind, c, side


def parse(mission):
    groups = re.split(", then | after you ", mission)
    if " after you " in mission:
        groups.reverse()
    jobs = []
    for group in groups:
        for clause in group.split(" and "):
            o = clause.split(" next to ")
            jobs.append(
                (
                    clause.split()[0],
                    describe(o[0]),
                    describe(o[1]) if len(o) > 1 else None,
                )
            )
    return jobs


class Reader(Explorer):
    def __init__(self, v):
        super().__init__(v)
        self.jobs = None
        self.origin = {}
        self.hand = None
        self.complete = False
        self.to_clear = None
        self.needs_space = False
        self.from_tile = None

    def observe(self, o):
        super().observe({**o, "mission": ""})
        if self.jobs is None:
            self.heading = self.face
            self.jobs = parse(o["mission"])
            self.mission = o["mission"]
        if self.complete:
            self.complete = False
            self.jobs.pop(0)

    def move(self):
        a = super().move()
        if not self.steps:
            if a == 3:
                self.from_tile = self.at + self.face
                self.hand = self.origin.pop(self.at + self.face, self.at + self.face)
            if a == 4:
                self.origin[self.at + self.face] = self.hand
                self.hand = None
            if self.label == "finish":
                self.complete = True
        return a

    def matches(self, tile, p, desc):
        k, c, side = desc
        if tile[0] != k or c is not None and c != tile[1]:
            return False
        if side is None:
            return True
        x = self.origin.get(p, p)
        if self.v >= 1:
            # A language reference is relative to the initial room, before any turns.
            for d in D:
                along = (x / d).real
                if along > 6 and k != 4 or along > 7:
                    return False
                if any(
                    self.world.get(i * d, (0,))[0] in (2, 4)
                    for i in range(1, int(along))
                ):
                    return False
        z = x / self.heading
        return {"front": z.real, "behind": -z.real, "left": -z.imag, "right": z.imag}[
            side
        ] > 0

    def plan(self):
        if not self.jobs:
            return []
        verb, what, where = self.jobs[0]
        r = self.routes()
        world = self.world
        hand = self.bag[0] != 1
        cargo = hand and self.matches(self.bag, self.hand, what)
        matched = [p for p in r if p in world and self.matches(world[p], p, what)]

        def run(path, label="finish"):
            self.label = label
            return path

        def putdown():
            spaces = [p for p in r if world.get(p, (0,))[0] == 1 and p != self.at]
            if not spaces:
                return []
            best = min(
                spaces,
                key=lambda p: len(r[p])
                + sum(30 if world.get(p + d, (0,))[0] == 4 else 1 for d in D),
            )
            if self.v >= 3:
                # Preserve approach paths to all reachable objects and unexplored tiles.
                def cost(q):
                    penalty = 0
                    if q == self.from_tile:
                        penalty += 300
                    for d in D:
                        z = q + d
                        if world.get(z, (0,))[0] == 4:
                            penalty += 50
                        if (
                            z in r
                            and z not in self.free
                            and not any(
                                z + f != q and z + f in self.free and z + f in r
                                for f in D
                            )
                        ):
                            penalty += 120
                    return penalty + len(r[q])

                best = min(spaces, key=cost)
            return run(r[best] + [4], "stow")

        if self.needs_space:
            self.needs_space = False
            return putdown()
        if self.to_clear is not None and self.to_clear in r:
            path = r[self.to_clear]
            self.to_clear = None
            self.needs_space = True
            return run(path + [3], "unblock")
        if self.v >= 2 and verb == "put" and not cargo:
            # Fetch the package only after finding a reachable delivery point.
            if not any(
                world.get(q, (0,))[0] == 1
                and any(
                    q + d in world and self.matches(world[q + d], q + d, where)
                    for d in D
                )
                for q in r
            ):
                matched = []
        if verb == "put" and cargo:
            for q in r:
                if world.get(q, (0,))[0] == 1 and any(
                    q + d in world and self.matches(world[q + d], q + d, where)
                    for d in D
                ):
                    return run(r[q] + [4])
        elif matched:
            p = matched[0]
            if verb == "go":
                return run(r[p] or [0, 1])
            if verb == "open":
                for p in matched:
                    if world[p][2] != 2 or self.bag[:2] == (5, world[p][1]):
                        return run(r[p] + ([5, 5] if world[p][2] == 0 else [5]))
            elif verb in ("pick", "put"):
                if hand:
                    return putdown()
                return run(r[p] + [3], "finish" if verb == "pick" else "carry")
        if cargo and verb != "put":
            return putdown()
        if hand and where and self.matches(self.bag, self.hand, where):
            return putdown()
        choices = []

        def option(path, bias, label):
            choices.append((len(path) + bias, len(choices), path, label))

        for p, path in r.items():
            k, c, s = world.get(p, (0, 0, 0))
            if k == 0 and path:
                option(path, 3, "look")
            if k == 4 and s == 1:
                option(path + [5], 0, "explore")
            if k == 4 and s == 2 and self.bag[:2] == (5, c):
                option(path + [5], -5, "unlock")
        if choices:
            _, _, path, label = min(choices)
            return run(path, label)
        if not self.v:
            return []
        locks = {
            world[p][1]
            for p in r
            if p in world and world[p][0] == 4 and world[p][2] == 2
        }
        for p in r:
            if world.get(p, (0,))[0] == 5 and world[p][1] in locks:
                if hand:
                    return putdown()
                return run(r[p] + [3], "key")
        if self.v >= 2:
            # A visible room can be unreachable. Identify the first object in
            # the way, free our only hand, then move it away from the door.
            for p in r:
                if world.get(p, (0,))[0] not in (5, 6, 7):
                    continue
                if not any(
                    (p + d not in r and world.get(p + d, (0,))[0] != 2)
                    or world.get(p + d, (0,))[0] == 4
                    and p + d not in r
                    for d in D
                ):
                    continue
                if hand:
                    self.to_clear = p
                    return putdown()
                self.needs_space = True
                return run(r[p] + [3], "unblock")
        return []
