"""Independent move-by-move validator, including all post-arrival occupancy."""

import sys, csv, gzip
from pathlib import Path


def parse(split):
    lines = iter(Path("raw/" + split + ".txt").read_text().splitlines())
    res = {}
    for top in lines:
        name, w, h, t = top.split()
        w, h = int(w), int(h)
        grid = "".join(next(lines) for _ in range(h))
        for _ in range(int(t)):
            k, i, n = next(lines).split()
            a = [tuple(map(int, next(lines).split())) for _ in range(int(n))]
            key = (name, k, i, n)
            assert key not in res
            res[key] = (w, grid, a)
    return res


def valid(w, g, a, paths):
    assert len(a) == len(paths)
    assert len({p[-1] for p in paths}) == len(paths)
    # A moving path must also avoid cells already permanently held.
    last = max(len(p) for p in paths)
    seen = [set() for _ in range(last)]
    edges = [set() for _ in range(last)]
    for (s, z), p in zip(a, paths):
        assert p and (p[0], p[-1]) == (s, z)
        v = p[0]
        for t, x in enumerate(p):
            assert 0 <= x < len(g) and g[x] in ".GS"
            assert abs(x // w - v // w) + abs(x % w - v % w) <= 1
            assert x not in seen[t] and (x, v) not in edges[t]
            seen[t].add(x)
            if v != x:
                edges[t].add((v, x))
            v = x
        for t in range(len(p), last):
            assert z not in seen[t]
            seen[t].add(z)
    return sum(len(p) - 1 for p in paths), last - 1


def judge(split):
    res = parse(split)
    results = {}
    with open("logs/" + split + ".csv") as f:
        for r in csv.DictReader(f):
            e = tuple(r[x] for x in ("map", "scen", "id", "n", "method"))
            assert e not in results
            assert 1 <= int(r["attempts"]) <= 4 and int(r["expanded"]) <= 240000
            results[e] = r
    solved = set()
    file = Path("logs/" + split + ".paths")
    with open(file) if file.exists() else gzip.open(str(file) + ".gz", "rt") as f:
        for line in f:
            if line.startswith("@"):
                key = tuple(line.split()[1:])
                w, g, a = res[key]
                continue
            method, n, cost, mk = line.split()
            e = key + (method,)
            assert e not in solved
            solved.add(e)
            paths = [list(map(int, next(f).split())) for _ in range(int(n))]
            assert valid(w, g, a, paths) == (int(cost), int(mk))
            assert (cost, mk) == (results[e]["cost"], results[e]["makespan"])
    assert solved == {k for k, r in results.items() if int(r["win"])}
    print(
        split,
        len(res),
        "instances,",
        len(results),
        "method-instance rows,",
        len(solved),
        "complete witnesses checked",
        flush=True,
    )


if __name__ == "__main__":
    for s in sys.argv[1:]:
        judge(s)
