"""Summarize recorded regret on common reward seeds."""
import csv
from pathlib import Path
from statistics import mean

with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 8 * 128 * 4
policies = {}
for name, target in [('W500',336.7),('Global',239.6),('S160',192.9),('A2',180.8)]:
    panel = [r for r in rows if r['policy']==name]
    assert all(int(r['T']) == 20000 and 0 <= int(r['reward']) <= 20000 for r in panel)
    vals = {(int(r['problem']),int(r['seed'])):float(r['regret']) for r in panel}
    assert set(vals) == {(i,j) for i in range(8) for j in range(9600,9728)}
    policies[name] = vals
    assert round(mean(v for (i,_),v in vals.items() if i<6),1) == target
    print(name, 'mean regret, P0–P5:',target, 'P6 and P7:', [round(mean(v for (i,_),v in vals.items() if i==j),1) for j in (6,7)])
for name,wins in [('Global',317),('W500',682)]:
    assert sum(v < policies[name][k] for k,v in policies['A2'].items() if k[0]<6)==wins
