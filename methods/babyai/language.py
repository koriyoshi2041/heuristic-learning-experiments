import gymnasium as gym
import contextlib
import io
import random
import json
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "minigrid"))
from baby import Reader
from run import xy, D


def play(env, seed, v, debug=False, record=False):
    with contextlib.redirect_stdout(io.StringIO()):
        o, _ = env.reset(seed=seed)
    bot = Reader(v)
    hist = []
    seen = Counter()
    steps = 0
    if debug:
        print(seed, o["mission"])
    while True:
        bot.observe(o)
        if not bot.steps:
            sig = (
                bot.at,
                bot.face,
                bot.bag,
                frozenset(bot.world.items()),
                len(bot.jobs),
            )
            seen[sig] += 1
            if seen[sig] >= 3:
                break
        if record:
            hist.append(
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
            hist[-1].extend([a, bot.label, len(bot.jobs)])
        steps += 1
        if debug and not bot.steps:
            print(steps, bot.label, bot.at, bot.face, bot.bag, bot.jobs[:1])
        o, reward, end, tr, info = env.step(a)
        if end or tr:
            break
    row = dict(
        task=env.spec.id,
        seed=seed,
        v=v,
        win=reward > 0 if steps else False,
        steps=steps,
        mission=o["mission"],
        left=bot.jobs[:1],
        label=bot.label,
        reward=round(reward if steps else 0, 5),
    )
    if record:
        with open(record, "w") as f:
            json.dump(
                dict(res=row, history=hist, mission=o["mission"]),
                f,
                separators=(",", ":"),
            )
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("versions")
    parser.add_argument("seeds", nargs="+", type=int)
    parser.add_argument("--task", default="BossLevel-v0")
    parser.add_argument("--log")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--record")
    parser.add_argument("--fresh", type=int)
    a = parser.parse_args()
    seeds = (
        a.seeds
        if not a.fresh
        else random.Random(a.fresh).sample(range(10000, 2**30), a.seeds[0])
    )
    env = gym.make("BabyAI-" + a.task)
    for v in a.versions:
        data = []
        for seed in seeds:
            r = play(env, seed, int(v), a.debug, a.record)
            data.append(r)
            if a.log:
                with open(a.log, "a") as f:
                    f.write(json.dumps(r) + "\n")
        print(
            a.task,
            v,
            sum(t["win"] for t in data),
            len(seeds),
            round(sum(t["reward"] for t in data) / len(seeds), 3),
            [t["seed"] for t in data if not t["win"]][:20],
            flush=True,
        )
    env.close()
