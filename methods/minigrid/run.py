from explore import Explorer, D
import gymnasium as gym
import argparse
import json
import numpy as np
from collections import Counter

tasks = [
    "ObstructedMaze-Full-v1",
    "BlockedUnlockPickup-v0",
    "KeyCorridorS6R3-v0",
    "LockedRoom-v0",
    "MultiRoom-N6-v0",
    "DoorKey-16x16-v0",
    "LavaCrossingS11N5-v0",
    "FourRooms-v0",
]


def xy(p):
    return [int(p.real), int(p.imag)]


def play(env, seed, v, debug=False, record=False):
    bot = Explorer(v)
    obs, info = env.reset(seed=seed)
    visits = Counter()
    history = []
    step = 0
    score = 0
    while True:
        bot.observe(obs)
        if not bot.steps:
            sig = (
                bot.at,
                bot.face,
                bot.bag,
                frozenset(bot.world.items()),
                frozenset(bot.seen),
            )
            visits[sig] += 1
            if visits[sig] > 2:
                break
        if record:
            history.append(
                [
                    xy(bot.at),
                    D.index(bot.face),
                    bot.bag,
                    [xy(p) + list(bot.world[p]) for p in sorted(bot.visible, key=xy)],
                ]
            )
        a = bot.move()
        if a is None:
            break
        if record:
            history[-1].extend([a, bot.label])
        if debug and not bot.steps:
            print(step + 1, bot.at, "RDLU"[D.index(bot.face)], a, bot.label, bot.bag)
        obs, score, end, out, info = env.step(a)
        step += 1
        if end or out:
            break
    if debug:
        for y in range(
            min(xy(z)[1] for z in bot.world), max(xy(z)[1] for z in bot.world) + 1
        ):
            print(
                "".join(
                    ">"
                    if x + y * 1j == bot.at
                    else " .#_DKoBG~"[bot.world.get(x + y * 1j, (0,))[0]]
                    for x in range(
                        min(xy(z)[0] for z in bot.world),
                        max(xy(z)[0] for z in bot.world) + 1,
                    )
                )
            )
    res = dict(
        env=env.spec.id,
        v=v,
        seed=seed,
        win=bool(score > 0),
        steps=step,
        reward=round(score, 5),
    )
    if record:
        with open(record, "w") as f:
            json.dump(
                dict(res=res, history=history, mission=bot.mission),
                f,
                separators=(",", ":"),
            )
    return res


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version", type=int)
    p.add_argument("indices")
    p.add_argument("seeds", nargs="+", type=int)
    p.add_argument("--log")
    p.add_argument("--debug", action="store_true")
    p.add_argument("--record")
    a = p.parse_args()
    for i in a.indices:
        env = gym.make("MiniGrid-" + tasks[int(i)])
        r = []
        for seed in a.seeds:
            res = play(env, seed, a.version, a.debug, a.record)
            r.append(res)
            if a.log:
                with open(a.log, "a") as f:
                    f.write(json.dumps(res) + "\n")
        print(
            env.spec.id,
            len(r),
            "wins",
            sum(t["win"] for t in r),
            "mean",
            round(np.mean([t["reward"] for t in r]), 3),
            "miss",
            [t["seed"] for t in r if not t["win"]][:6],
            flush=True,
        )
        env.close()
