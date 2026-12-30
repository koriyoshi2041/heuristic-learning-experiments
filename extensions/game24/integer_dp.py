"""Exhaustively test all integer-only arithmetic trees using independent subset DP."""
from itertools import combinations
import csv

def reachable(source):
    values=list(map(int,source.split()))
    tab={1<<i:{x} for i,x in enumerate(values)}
    for bits in range(2,5):
        for items in combinations(range(4),bits):
            mask=sum(1<<i for i in items)
            out=set()
            left=(mask-1)&mask
            while left:
                right=mask^left
                for a in tab[left]:
                    for b in tab[right]:
                        out.update((a*b,a+b,a-b))
                        if b!=0 and a%b==0: out.add(a//b)
                left=(left-1)&mask
            tab[mask]=out
    return 24 in tab[15]
rows=list(csv.DictReader(open('predictions.csv')))
misses=[r['cards'] for r in rows if not reachable(r['cards'])]
assert misses==[r['cards'] for r in rows if not r['integer']]
print(f'{len(misses)} integer-infeasible puzzles independently verified')
