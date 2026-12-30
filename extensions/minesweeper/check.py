"""Check paired expert-board outcomes and common seeds."""
import csv
import random
from pathlib import Path

with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
seeds = random.Random(913610).sample(range(1 << 31),1000)
assert len(rows) == 6000
starts = {}
for mode,total in zip(range(-2,4), [459,310,55,308,525,483]):
    panel = [r for r in rows if int(r['mode']) == mode]
    assert [int(r['seed']) for r in panel] == seeds
    assert sum(int(r['win']) for r in panel) == total
    for r in panel:
        assert r['win'] in ('0','1') and 0 <= int(r['opened']) <= 382
        if mode >= 0:
            p = (int(r['x']),int(r['y']))
            assert starts.setdefault(r['seed'],p) == p
    print(mode,total,'wins / 1000')
