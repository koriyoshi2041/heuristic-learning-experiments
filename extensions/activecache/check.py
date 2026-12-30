"""Replay the saved policy masks, paying for each completed work item."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read(stem):
    with (ROOT/(stem+'.csv')).open() as f:
        return list(csv.DictReader(f))

assert len(read('past'))==512
for batch in (1,2):
    rows = read(f'choices{batch}')
    hold = {(r['world'],int(r['x'])):(float(r['A']),float(r['B'])) for r in read(f'holdout{batch}')}
    assert len(hold)==8*16 and len(rows)==768*8*5*2
    base = {(r['stream'],r['world']):r['order_hex'] for r in rows if r['method']=='arrival' and r['budget']=='8'}
    assert len(base)==768*8
    totals = defaultdict(lambda:[0.]*4)
    seen = set()
    for r in rows:
        world = r['world']
        method,budget = r['method'],int(r['budget'])
        panel = r['stream'],world,method,budget
        assert panel not in seen
        seen.add(panel)
        order = r['order_hex']
        orig = base[r['stream'],world]
        assert order[:2]==orig[:2] and len(set(order))==len(order)==budget
        assert set(order)<=set(orig) and (method!='arrival' or order==orig[:budget])
        untried = set(range(16))-{int(c,16) for c in orig}
        assert len(untried)==8
        mask = int(r['mask'])
        costs = [hold[world,x][(mask>>x)&1] for x in range(16)]
        unseen = sum(costs[x] for x in untried)/8
        cost = int(r['paid'])
        weight = (3 if world[0]=='r' else 1)/(12*768)
        for k,v in enumerate([unseen,sum(costs)/16,cost,cost+sum(costs)]):
            totals[method,budget][k] += weight*v
    for r in read(f'summary{batch}'):
        if r['world']=='all':
            computed=totals[r['method'],int(r['budget'])]
            assert all(abs(a-float(r[key]))<1e-7 for a,key in zip(computed,['unseen','all','paid','total16']))
    for b in (6,8):
        first,active = totals['arrival',b],totals['choose',b]
        print('Batch',batch,'after',b,'unseen misses saved',round(first[0]-active[0],4),
              'total expected savings with 16 later batches',round(first[3]-active[3],3))
