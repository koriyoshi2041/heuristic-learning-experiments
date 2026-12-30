"""Reconstruct the graphs, check each clique and count recoveries."""
import csv
import hashlib
import itertools
from collections import defaultdict
from pathlib import Path
import graphs

for split, n, p, seeds, expected in [
    ('test',620,.64,range(31031,31047),{4:26,3:28,5:24,6:32,10:52,11:78}),
    ('scale',700,.60,range(35107,35119),{4:32,3:22,6:28,11:49}),
]:
    panels = defaultdict(list)
    with (Path(__file__).parent/f'{split}.csv').open() as f:
        for r in csv.DictReader(f):
            panels[int(r['name'].split('-')[-1]),float(r['q'])].append(r)
    mixtures = [.06,.1,.15,.2,.35,.7] + ([0,1] if split=='test' else [])
    assert set(panels) == set(itertools.product(seeds,mixtures))
    totals = dict.fromkeys(expected,0)
    for (seed,q),rows in panels.items():
        graph = graphs.planted(seed,q,n=n,k=23,p=p)
        digest = hashlib.sha256(graphs.pack(graph)).hexdigest()
        assert sorted(int(r['mode']) for r in rows) == sorted(expected)
        for r in rows:
            assert r['graph'] == digest
            chosen = {int(v) for v in r['vertices'].split()}
            assert len(chosen) == int(r['size']) and min(chosen)>=0 and max(chosen)<n
            assert all(graphs.linked(graph[1],i,j) for i,j in itertools.combinations(chosen,2))
            recovered = int(chosen==graph[2])
            assert recovered == int(r['planted'])
            if 0 < q < 1:
                totals[int(r['mode'])] += recovered
    assert totals==expected
    print(split, 'exact recoveries:', totals, 'out of',len(seeds)*6)
