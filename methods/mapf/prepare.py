"""Read exactly the selected archive members. Driver sees passability + start/goal coordinates."""

import zipfile
from pathlib import Path

P = Path(__file__).resolve().parent


class Corpus:
    def __init__(self):
        self.z = {
            k: zipfile.ZipFile(P / f"zip/{k}.zip")
            for k in ("map", "scen-even", "scen-random")
        }

    def read(self, m, k, id):
        l = self.z["map"].read(m + ".map").decode().splitlines()
        h, w = int(l[1].split()[1]), int(l[2].split()[1])
        grid = l[4 : 4 + h]
        assert len(grid) == h and all(len(r) == w for r in grid)
        data = (
            self.z["scen-" + k]
            .read(f"scen-{k}/{m}-{k}-{id}.scen")
            .decode()
            .splitlines()
        )
        assert "version" in data[0]
        cases = []
        for t in data[1:]:
            if not t.strip():
                continue
            row = t.split()
            x, y, a, b = map(int, row[4:8])
            assert grid[y][x] in ".GS" and grid[b][a] in ".GS"
            cases.append((y * w + x, b * w + a))
        return w, h, grid, cases

    def batch(self, name, names, configs):
        from io import StringIO

        out = StringIO()

        for m in names:
            trials = []
            for k, id, n in configs[m]:
                w, h, g, cases = self.read(m, k, id)
                assert len(cases) >= n > 0
                data = cases[:n]
                assert len(set(a for a, b in data)) == len(set(b for a, b in data)) == n
                trials.append((k, id, n, data))

            print(m, w, h, len(trials), file=out)
            print(*g, sep="\n", file=out)
            for k, id, n, data in trials:
                print(k, id, n, file=out)
                for a, b in data:
                    print(a, b, file=out)
        text = out.getvalue()
        (P / f"raw/{name}.txt").write_text(text)


levels = {
    "warehouse-20-40-10-2-1": (210, 340),
    "warehouse-20-40-10-2-2": (210, 340),
    "empty-48-48": (230, 360),
    "maze-128-128-2": (55, 92),
    "random-32-32-10": (75, 100),
    "random-64-64-20": (130, 210),
    "room-64-64-16": (140, 240),
    "den312d": (116, 190),
}

if __name__ == "__main__":
    c = Corpus()

    def size(m, g, j):
        return min(len(c.read(m, g, j)[3]), levels[m][(j - 1) % 2])

    cases = [(g, j) for g in ["random", "even"] for j in range(6, 12)]
    (P / "raw").mkdir(exist_ok=True)
    c.batch(
        "fresh",
        list(levels),
        {m: [(g, j, size(m, g, j)) for g, j in cases] for m in levels},
    )
