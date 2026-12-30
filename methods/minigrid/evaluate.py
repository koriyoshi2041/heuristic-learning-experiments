from run import gym, json, play, tasks
from random import Random

seeds = Random(180534).sample(range(10000, 2**30), 100)
with open("maze_test.jsonl", "x") as f:
    for t in tasks[:3]:
        env = gym.make("MiniGrid-" + t)
        for v in [2, 4]:
            rows = []
            for seed in seeds:
                row = play(env, seed, v)
                f.write(json.dumps(row) + "\n")
                rows.append(row)
            print(
                t,
                v,
                sum(r["win"] for r in rows),
                round(sum(r["reward"] for r in rows) * 0.01, 4),
                flush=True,
            )
            f.flush()
        env.close()
