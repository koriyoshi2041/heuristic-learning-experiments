"""Game of 24. All solvers see the same 4 cards; solutions are checked in verify.py."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import csv, sys, time
DATA=Path('24.csv')
TARGET=F(24)

def combine(a,b):
    x,p=a
    y,q=b
    yield x*y,f'({p}*{q})'
    yield x+y,f'({p}+{q})'
    yield x-y,f'({p}-{q})'
    yield y-x,f'({q}-{p})'
    if y: yield x/y,f'({p}/{q})'
    if x: yield y/x,f'({q}/{p})'

def children(state):
    for i,j in combinations(range(len(state)),2):
        rest=tuple(item for k,item in enumerate(state) if k not in (i,j))
        for pair in combine(state[i],state[j]): yield (*rest,pair)

@lru_cache(None)
def factors(x):
    return int(bool(x) and 24%abs(x)==0)

def heuristic(values):
    return (sum(v.denominator!=1 for v in values),
            -sum(factors(v) for v in values),
            sum(v<=0 for v in values),
            min(abs(24-v) for v in values),
            min(abs(24-x*y) for x,y in combinations(values,2)),
            sum(abs(v) for v in values))

def beam(start,width=5):
    """Give every pair of survivors an exact endgame check, including fractions."""
    seen=0
    bucket={}
    for state in children(start):
        seen+=1
        key=tuple(sorted(t[0] for t in state))
        bucket.setdefault(key,state)
    frontier=[bucket[k] for k in sorted(bucket,key=heuristic)[:width]]
    visited=set()
    for path in frontier:
        for state in children(path):
            seen+=1
            key=tuple(sorted(t[0] for t in state))
            if key in visited: continue
            visited.add(key)
            for v,s in combine(*state):
                seen+=1
                if v==24: return s,seen
    return '',seen

@lru_cache(None)
def inverse(x,t):
    # All values z such that combining x and z can produce t.
    values={t-x,t+x,x-t}
    if x: values.add(t/x)
    if x and t: values.add(x/t)
    if x: values.add(t*x)
    return frozenset(values)

def reverse(start,integer_only=False):
    # Meet after one merge. For each possible last card, solve the other three
    # toward a derived target. Also include trees whose final split is 2+2.
    work=0
    for i,j in combinations(range(4),2):
        a,b=[item for k,item in enumerate(start) if k not in (i,j)]
        candidates={}
        for u in combine(start[i],start[j]):
            work+=1
            if not integer_only or u[0].denominator==1: candidates.setdefault(u[0],u)
        for left,right in [(a,b),(b,a)]:
            for t in sorted(inverse(right[0],TARGET)):
                if integer_only and t.denominator!=1: continue
                work+=1
                zset=candidates.keys() & inverse(left[0],t)
                for z in sorted(zset):
                    for pair in combine(candidates[z],left):
                        work+=1
                        if pair[0]!=t: continue
                        for v,s in combine(pair,right):
                            work+=1
                            if v==TARGET: return s,work
        for other in combine(a,b):
            work+=1
            if integer_only and other[0].denominator!=1: continue
            for z in sorted(candidates.keys() & inverse(other[0],TARGET)):
                for v,s in combine(candidates[z],other):
                    work+=1
                    if v==TARGET: return s,work
    return '',work

if __name__=='__main__':
    raw=Path(sys.argv[1]) if len(sys.argv)>1 else DATA
    tasks=[r['Puzzles'] for r in csv.DictReader(raw.open())]
    assert len(tasks)==1362 and len(set(tasks))==len(tasks)
    rows=[dict(index=i,cards=q) for i,q in enumerate(tasks)]
    for name,solve in [('beam5',beam),('beam10',lambda s:beam(s,10)),('integer',lambda s:reverse(s,True)),('reverse',reverse)]:
        start=time.monotonic()
        for row in rows:
            factors.cache_clear()
            inverse.cache_clear()
            q=tuple((F(int(x)),x) for x in row['cards'].split())
            row[name],row[name+'_work']=solve(q)
        print(name,sum(bool(r[name]) for r in rows[900:1000]),sum(bool(r[name]) for r in rows),round(time.monotonic()-start,3),flush=True)
    with Path('predictions.csv').open('w') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
