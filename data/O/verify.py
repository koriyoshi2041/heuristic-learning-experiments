"""Offline FetchSlide check, Python + NumPy, run with python -B verify.py.

trials.csv contains final distances in metres at the main and alternate probe.
routes.csv contains frozen stroke maps indexed by message and grid cell.
jobs.csv contains logged outcomes S and T and chosen strokes (0 S, 1 T).
Reconstruct the binary policies, score the continuous and static controls
from logged actions, and resample paired tables. No refitting or simulation.
The hindsight ceiling is an additional descriptive check on these same jobs.
"""
from pathlib import Path
import csv
import numpy as np

def rows(name):
    with Path(__file__).with_name(name+'.csv').open(newline='') as f:
        return list(csv.DictReader(f))
probes=rows('trials')
jobs=rows('jobs')
tables=[f'{s}{i:02}' for i in range(1,17) for s in 'LHMD']
assert [p['table'] for p in probes]==tables
assert [(r['table'],int(r['job'])) for r in jobs]==[(t,i) for t in tables for i in range(1,97)]
def mat(k):
    return np.array([int(r[k]) for r in jobs]).reshape(64,96)
grid,S,T=map(mat,['grid','S','T'])
assert np.isin([S,T],[0,1]).all() and grid.min()>=0 and grid.max()<80
def bits(s,t,prefix=''):
    return np.array([2*int(float(p[prefix+'S_m'])<s)+int(float(p[prefix+'T_m'])<t) for p in probes])
codes=dict(pair=bits(.10,.085),win=bits(.05,.05),shared=bits(.085,.085),
           alt_win=bits(.05,.05,'alt_'),alt_pair=bits(.09,.035,'alt_'))
codes['onlyT']=codes['pair']%2
routes={(r['method'],int(r['message'])):r['actions'] for r in rows('routes')}
assert all(len(s)==80 and set(s)<={'S','T'} for s in routes.values())
wins={}
for m in [*codes,'pooled','guard','radius','along','plane']:
    a=mat(m)
    assert np.isin(a,[0,1]).all()
    if m in codes:
        book=np.array([list(routes[m,c]) for c in codes[m]])
        predicted=np.take_along_axis(book,grid,axis=1)=='T'
        assert np.array_equal(a,predicted),m
    # No method revises its choice within a cell during work. Pooled
    # additionally must use one common map across all tables.
    bucket=grid if m=='pooled' else np.arange(64)[:,None]*80+grid
    assert np.intersect1d(bucket[a==0],bucket[a==1]).size==0,m
    wins[m]=np.where(a,T,S)
fee={'pooled':0,'onlyT':1}
all_tables=np.ones(64,bool)
miss=codes['win']==0
assert miss.sum()==58
# Four independently resampled strata, 16 tables apiece. Condition on
# the double misses after drawing whole tables, retaining paired outcomes.
rng=np.random.Generator(np.random.PCG64(4607051))
draws=np.hstack([4*rng.integers(0,16,(25000,16))+g for g in range(4)])
def delivered(m,h=96):
    return wins[m][:,:h-fee.get(m,2)].sum(1)
def contrast(left,right,mask=all_tables,h=96):
    a,b=delivered(left,h),delivered(right,h)
    diff=a-b
    use=mask[draws]
    boot=(diff[draws]*use).sum(1)/use.sum(1)
    lo,hi=np.quantile(boot,[.025,.975])*100/h
    print(f'{mask.sum()} x {h}: {left} {a[mask].sum()} vs {right} {b[mask].sum()}, '
          f'{diff[mask].mean()*100/h:+.3f} pp [{lo:.3f}, {hi:.3f}]')
    return lo
primary=[contrast('pair','win'),contrast('pair','win',miss),contrast('pair','pooled')]
margin=[contrast('pair',m) for m in ['radius','along','plane','guard']]
assert min(primary)>0 and min(margin)<-1
assert [delivered(m).sum() for m in ('pair','win','pooled','radius','along','plane','guard','alt_win')]==[4363,4113,4087,4434,4438,4439,4276,4280]
assert delivered('win')[miss].sum()==3629
print('Joint positive gain',min(primary)>0,'within 1 pp of all continuous controls',min(margin)>-1)
for m in ['alt_win','shared','onlyT']:
    contrast('pair',m)
contrast('alt_pair','alt_win')
for h in (16,32,48,64):
    contrast('pair','pooled',h=h)
for mask in (miss,all_tables):
    # Charge two probes, then give an oracle the realized counterfactual
    # outcomes on all 94 jobs. One fixed action per (success code, cell).
    idx=(80*codes['win'][mask,None]+grid[mask,:94]).ravel()
    counts=[np.bincount(idx,weights=x[mask,:94].ravel(),minlength=320) for x in (S,T)]
    bound=int(np.maximum(*counts).sum())
    actual=delivered('pair')[mask].sum()
    print('Tables',mask.sum(),'jobs',mask.sum()*94,'distance codes 00/01/10/11',
          np.bincount(codes['pair'][mask],minlength=4),'success-bit ceiling',bound,
          'distance-bit output',actual,'difference',actual-bound)
    assert bound==(3660 if mask.sum()==58 else 4150)
    assert actual==(3888 if mask.sum()==58 else 4363)
