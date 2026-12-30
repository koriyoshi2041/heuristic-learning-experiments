from cases import *
import csv

s = sys.argv[1]
items = {name: (c, n, ref, a) for name, c, n, ref, a, split in cases() if split == s}
rows = {}
for line in open(f"{s}.txt"):
    name, method, num, k, t, *b = line.split()
    c, n, ref, a = items[name]
    bins = [list(map(int, x.strip(",").split(","))) for x in b]
    assert (
        int(num) == len(bins)
        and sorted(sum(bins, [])) == sorted(a)
        and all(0 < sum(l) <= c for l in bins)
    )
    rows.setdefault(name, dict(name=name, ref=ref, volume=(sum(a) + c - 1) // c))[
        method
    ] = len(bins)
    rows[name][method + "_ms"] = float(t)
assert rows.keys() == items.keys()
assert all(all(m in r for m in ("BFD", "pairs", "repair")) for r in rows.values())
with open(f"{s}.csv", "w") as f:
    writer = csv.DictWriter(f, fieldnames=list(next(iter(rows.values()))))
    writer.writeheader()
    writer.writerows(rows.values())

for family in ("u", "t"):
    sub = [row for key, row in rows.items() if key.lower().startswith(family)]
    print(
        family,
        len(sub),
        "at the volume bound",
        {k: sum(r[k] == r["volume"] for r in sub) for k in ("BFD", "pairs", "repair")},
    )
