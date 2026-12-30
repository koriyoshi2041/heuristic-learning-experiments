import sys, random
from pathlib import Path


def cases():
    for i in range(1, 9):
        inp = iter(Path(f"data/binpack{i}.txt").read_text().split())
        for j in range(int(next(inp))):
            name, c, n, ref = (
                next(inp),
                round(float(next(inp)) * 10),
                int(next(inp)),
                int(next(inp)),
            )
            a = [round(10 * float(next(inp))) for _ in range(n)]
            random.Random(909121 + i * 100 + j).shuffle(a)
            yield name, c, n, ref, a, "dev" if j < 4 else "test"


if __name__ == "__main__":
    for name, c, n, ref, a, s in cases():
        if s == sys.argv[1]:
            print(name, c, n, *a)
