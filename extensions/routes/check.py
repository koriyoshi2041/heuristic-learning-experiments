"""Audit held-out route scores and paired evaluation budgets."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

for task, target, size in [('cvrp',{-1:60,3:96},47),('tsp',{-1:16,1:42,3:43},27)]:
    with (Path(__file__).parent/f'{task}.csv').open() as f:
        rows = list(csv.DictReader(f))
    pairs = defaultdict(list)
    for r in rows:
        pairs[r['name'],int(r['seed'])].append(r)
        n = int(r['n']) if task=='tsp' else int(r['name'].split('-n')[1].split('-')[0])-1
        assert int(r['used']) == n*n*(240 if task=='tsp' else 6000)
        assert abs((int(r['cost'])/int(r['optimum'])-1)*100 - float(r['gap'])) < 1e-8
        if task=='cvrp':
            assert r['name'].startswith(('B-','P-'))
        else:
            assert 107<=n<=442
    assert len(pairs)==size*3 and len({k[0] for k in pairs})==size
    assert {k[1] for k in pairs} == {509,1301,2707}
    for panel in pairs.values():
        assert sorted(int(r['mode']) for r in panel)==sorted(target)
        assert len({r['optimum'] for r in panel}) == 1
    for mode,hits in target.items():
        gaps = [float(r['gap']) for r in rows if int(r['mode'])==mode]
        assert gaps.count(0)==hits
        print(task,mode,hits,'/',len(pairs),'optima, mean gap',round(mean(gaps),3),'%')
