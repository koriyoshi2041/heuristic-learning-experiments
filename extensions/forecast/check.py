"""Aggregate matched stream results by forecast and generator."""
import csv
from pathlib import Path
from statistics import mean

for file,n,targets in [
    ('horizon',24,{'Fun':2019.542,'Static':2017.083,'100':2008.708,'80':2025.958}),
    ('reserve',16,{'Fun':1215.938,'Old80':1215.,'Guard80':1212.312,'Old100':1204.,'Guard100':1206.688})
]:
    with (Path(__file__).parent/(file+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==n*2*9
    for family in ('WB','OR'):
        panel=[r for r in rows if r['family']==family]
        assert len({r['mode'] for r in panel})==9
        for mode in sorted({r['mode'] for r in panel}):
            sub=[r for r in panel if r['mode']==mode]
            assert sorted(int(r['j']) for r in sub)==list(range(n))
            assert all(int(r['lb'])<=int(r['bins'])<=int(r['n']) for r in sub)
            score=mean(int(r['bins']) for r in sub)
            if family=='WB' and mode in targets:
                assert abs(score-targets[mode])<.00051
            print(file,family,mode,round(score,3))
