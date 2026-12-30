"""Verify aggregate hits and the fixed-budget prefix mixtures."""
from pathlib import Path
import csv
from stop import classify

with (Path(__file__).parent/'summary.csv').open() as f:
    records=list(csv.DictReader(f))
for panel,group,n,hits in [('original','all',2368,2116),('original','latin',1451,1213),
                           ('papluca','all',7000,6133),('papluca','latin',4000,3157)]:
    data={r['method']:r for r in records if r['panel']==panel and r['group']==group}
    for r in data.values():
        assert int(r['n'])==n
        assert abs(float(r['expected_hits'])-float(r['accuracy_pct'])*n/100)<.01
    assert float(data['gap2']['expected_hits'])==hits
    for kind in (['fixed','script'] if group=='all' else ['fixed']):
        low,high=sorted([k for k in data if k.startswith(kind+'_') and k[-1].isdigit()])
        mixed=data[kind+'_matched']
        p=float(mixed['mix_high_probability'])
        for key,tol in [('mean_characters',.0002),('expected_hits',.01)]:
            estimate=(1-p)*float(data[low][key])+p*float(data[high][key])
            assert abs(estimate-float(mixed[key]))<tol
        assert mixed['mean_characters']==data['gap2']['mean_characters']
    print(panel,group,hits,'/',n,'at mean characters',data['gap2']['mean_characters'])
assert classify('a'*100,lambda x:[('a',int(len(x)>=20)*2),('b',0)])==('a',20)
