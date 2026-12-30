"""Compare time-weighted penalties with aligned job instances and seeds."""
import csv
from pathlib import Path

with (Path(__file__).parent/'scores.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==5*375
costs={}
for method,total in [(0,82451769),(1,82012210),(2,82222659),(15,82030653),(11,81896048)]:
    data=[r for r in rows if int(r['method'])==method]
    costs[method]={(int(r['instance']),int(r['seed'])):int(r['cost']) for r in data}
    assert set(costs[method])=={(i,j) for i in range(1,126) for j in (31,41,59)}
    assert all(int(r['n'])==100 and int(r['used'])<=2048 for r in data)
    assert sum(costs[method].values())==total
    print('method',method,'total penalty',total)
delta=[v-costs[11][k] for k,v in costs[1].items()]
assert (sum(v>0 for v in delta),delta.count(0),sum(v<0 for v in delta))==(237,89,49)
