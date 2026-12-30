"""Independent pure-Python audit of the one-bit policies and score table."""
import json,csv
from collections import Counter,defaultdict
from bisect import bisect_left
from statistics import mean
from pathlib import Path
P=Path(__file__).resolve().parent
def read(f):
    with (P/f).open() as src:return list(csv.DictReader(src))
data=json.loads((P/'policy.json').read_text())
menu=read('menu.csv')
assert len(set(x['start'] for x in menu))==256
def cls(x):return 3*bisect_left(data['bins'][0],float(x['angle']))+bisect_left(data['bins'][1],float(x['length']))
C=[cls(x) for x in menu]
summary={r['method']:r for r in read('results.csv')}
cross=Counter();net=Counter()
for e in range(1,7):
    rows=read(f'E{e}.csv')
    assert len(rows)==256 and all(row['start']==x['start'] and row['cost']=='2' for row,x in zip(rows,menu))
    score=defaultdict(list)
    for i,row in enumerate(rows[:128]):
        cell=C[i]
        distance=float(row['dt' if data['first'][cell] else 'ds'])*100
        choices={}; bits={}
        for k in ['success','learned','static','local','fixed10']:
            bits[k]=int(distance<data[k]['cut'][cell])
            sel=data[k]['after'][cell][bits[k]]
            choices[k]=sel
            score[k].append(sum(int(t['T' if sel[g] else 'S']) for t,g in zip(rows[128:],C[128:])))
        same=bits['success']==bits['learned']
        flip=choices['success']!=choices['learned']
        cross[same,flip]+=1
        net[same,flip]+=score['learned'][-1]-score['success'][-1]
    for m in score:assert mean(score[m])==float(summary[m]['E'+str(e)])
print('All six tables and both actions, 3072 physical episodes. All primary policy scores match.')
for key,count in cross.items():print('same bit, changed table',key,'n',count,'gain per 128',net[key]/768)
