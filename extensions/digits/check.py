"""Calculate joint correctness across all translations of each digit."""
import csv
from pathlib import Path

with (Path(__file__).parent/'hits.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows)==20000
for size,original,targets in [(154,9511,[5265,9506]),(147,9526,[5009,9518])]:
    panel = [r for r in rows if int(r['bytes'])==size]
    assert [int(r['index']) for r in panel] == list(range(10000))
    for flag,total in enumerate(targets):
        keys = [d+str(flag) for d in ['up','down','left','right']]
        assert sum(int(r['original'+str(flag)]) for r in panel)==original
        assert all(r[k] in ('0','1') for k in keys for r in panel)
        assert sum(all(r[k]=='1' for k in keys) for r in panel)==total
        print(size,'centering',flag,total,'/ 10000 correct in all four directions')
