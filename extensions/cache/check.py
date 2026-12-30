"""Check trace totals and the offline bound."""
import csv
from pathlib import Path
from statistics import mean

with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len({r['trace'] for r in rows}) == 6
assert len({(r['trace'],r['capacity']) for r in rows}) == len(rows) == 27
for name,total in zip(['MIN','LRU','ARC','SIEVE','Reuse','Decay','Blend'],
                      [8383591,12994476,12584356,13476262,12547603,14544487,12528617]):
    assert sum(int(r[name]) for r in rows) == total
    assert all(int(r['MIN']) <= int(r[name]) <= int(r['n']) for r in rows)
    print(name,total,'misses, unweighted mean rate',round(mean(int(r[name])/int(r['n']) for r in rows)*100,3),'%')
