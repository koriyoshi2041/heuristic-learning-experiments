import argparse
import json
import time
import gymnasium as gym
import numpy as np
from driver import Driver


def episode(env, seed, version, record=False, debug=False):
    policy = Driver(version)
    image, _ = env.reset(seed=seed)
    score = 0
    frames = []
    data = []
    for step in range(1, 1001):
        action = policy(image)
        if record:
            frames.append(image)
        if debug or record:
            data.append(
                [step, round(score, 2), *np.round(action, 3).tolist(), *policy.note]
            )
        image, r, end, timeout, info = env.step(action)
        score += r
        if end or timeout:
            break
    if record:
        np.savez_compressed(
            record,
            frames=np.array(frames + [image]),
            data=np.array(data),
            score=score,
            seed=seed,
            version=version,
        )
    if debug:
        for row in data[::debug]:
            print(" ".join("%6.2f" % v for v in row))
    return dict(
        version=version,
        seed=seed,
        lap=bool(info.get("lap_finished")),
        score=round(score, 2),
        steps=step,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version", type=int)
    p.add_argument("seeds", nargs="+", type=int)
    p.add_argument("--record")
    p.add_argument("--debug", default=0, type=int)
    p.add_argument("--log")
    args = p.parse_args()
    env = gym.make("CarRacing-v3")
    results = []
    for seed in args.seeds:
        t = time.monotonic()
        res = episode(env, seed, args.version, args.record, args.debug)
        results.append(res)
        if args.log:
            with open(args.log, "a") as f:
                f.write(json.dumps(res) + "\n")
        print(res, round(time.monotonic() - t, 2), flush=True)
    env.close()
    print(
        "mean",
        round(np.mean([r["score"] for r in results]), 2),
        "laps",
        sum(r["lap"] for r in results),
        "/",
        len(results),
    )
