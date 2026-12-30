"""Compare the same MAPF jobs and the separate controlled parking task."""
import csv
from pathlib import Path

def read(name):
    with (Path(__file__).parent/name).open() as f:
        return list(csv.DictReader(f))

for name,n,targets in [
    ('blind.csv',10,{'repair':(154,173),'s_repair':(71,121),'sp':(139,178),'risk':(184,198)}),
    ('retroblind.csv',5,{'volume':(136,194),'SL':(71,187)})
]:
    rows=read(name)
    assert len(rows)==200*n
    keys={(r['map'],r['scen'],r['id']) for r in rows}
    assert len(keys)==200 and len({k[0] for k in keys})==10
    for method in {r['method'] for r in rows}:
        subset=[r for r in rows if r['method']==method]
        assert len(subset)==200 and {(r['map'],r['scen'],r['id']) for r in subset}==keys
        assert all(int(r['expanded'])<=240000 and int(r['attempts'])<=4 for r in subset)
        counts=tuple(sum(int(r[key]) for r in subset) for key in ('first','win'))
        if method in targets:
            assert counts==targets[method]
            print(name,method,'first, final:',counts)
rows=read('parking.csv')
assert len(rows)==8640
keys={(r['map'],r['file'],r['row'],r['onroute']) for r in rows}
assert len(keys)==2160
for method,target in [('retry',(2358,1078922,197)),('yield',(2162,526164,1080)),
                      ('path',(2162,526164,1080)),('gate',(2161,363985,197))]:
    subset=[r for r in rows if r['method']==method]
    assert {(r['map'],r['file'],r['row'],r['onroute']) for r in subset}==keys
    assert all(int(r['win']) and int(r['cut'])==(int(r['detour'])<0) for r in subset)
    assert tuple(sum(int(r[k]) for r in subset) for k in ['attempts','nodes','move'])==target
    print(method,'attempts, expansions, departures:',target)
