"""Audit task coverage and solved flags without the external card data."""
import csv
from pathlib import Path

with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
assert [int(r['index']) for r in rows] == list(range(1362))
for name,full,subset in [('beam5',1173,89),('beam10',1289,98),('integer',1346,100),('reverse',1362,100)]:
    assert all(r[name] in ('0','1') and int(r[name+'_work'])>=0 for r in rows)
    assert sum(int(r[name]) for r in rows)==full
    assert sum(int(r[name]) for r in rows[900:1000])==subset
    print(name,full,'/ 1362, subset',subset,'/ 100')
