"""Verify matching, budgets and objective scores without redistributing instances."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

def panel(name, modes, count):
    with (Path(__file__).parent / (name+'.csv')).open() as f:
        data = list(csv.DictReader(f))
    pairs = defaultdict(list)
    for r in data:
        pairs[r.get('name',r.get('instance')), int(r['seed'])].append(int(r['mode']))
    assert len(pairs)==count and all(sorted(v)==sorted(modes) for v in pairs.values())
    return data

def hits(data, field, ref, targets):
    for mode, target in targets.items():
        selected = [r for r in data if int(r['mode'])==mode]
        assert sum(float(r[field])==float(r[ref]) for r in selected)==target
    print(field,'reference hits by mode',targets)

def gaps(data, field, ref, targets, sign=1):
    for mode,target in targets.items():
        vals = [sign*100*(float(r[field])/float(r[ref])-1)
                for r in data if int(r['mode'])==mode]
        assert abs(mean(vals)-target)<0.00051, (mode,mean(vals),target)
    print(field,ref,'mean percentage gaps by mode',targets)

clique = panel('clique',[0,1,3,4],102)
hits(clique,'size','ref',{0:72,1:81,4:84,3:101})
color = panel('color',[0,1,6],132)
hits(color,'colors','ref',{0:9,1:62,6:71})
hits([r for r in color if r['name'].startswith('queen')],'colors','ref',{0:3,1:18,6:30})
shop = panel('shop',[1,2,3,6],246)
assert all(int(r['candidates'])==16384 for r in shop)
gaps(shop,'cost','ub',{2:5.828,6:4.010})
cover = panel('cover',[0,1,2,5],66)
hits(cover,'cost','opt',{2:31,5:44})
gaps(cover,'cost','opt',{2:1.707,5:.656})
facility = panel('facility',[0,1,2],132)
pmed = [r for r in facility if int(r['p'])>0]
assert len(pmed)==96*3
hits(pmed,'cost','opt',{1:64,2:74})
gaps(pmed,'cost','opt',{1:.084,2:.036})
cut = panel('cut',[1,2,3,4],75)
gaps(cut,'cut','ref',{3:1.319,4:1.219},-1)
