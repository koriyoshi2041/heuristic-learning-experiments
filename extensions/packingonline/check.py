"""Audit recorded assignments and compare the number of occupied bins."""
import csv
from pathlib import Path
from statistics import mean

with (Path(__file__).parent/'streams.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==24
counts={}
for r in rows:
    ids=list(map(int,r['indices'].split()))
    assert len(ids)==int(r['n'])==5000 and int(r['c'])==100
    base=int(r['mode']=='Fun')
    assert set(ids)==set(range(base,base+int(r['bins'])))
    counts[int(r['j']),r['mode']]=int(r['bins'])
baseline=[counts[i,'Fun'] for i in range(12)]
rule=[counts[i,'25.0.50.20'] for i in range(12)]
assert sum(baseline)==24301 and sum(rule)==24273
assert sum(a>b for a,b in zip(baseline,rule))==9 and all(a>=b for a,b in zip(baseline,rule))
print('mean bins per stream',mean(baseline),mean(rule))
