"""Feature-weight update and matched-count interventions."""
import random,json
from collections import Counter

FIX='risk short long sp SL LS volume longtail allwalls random exit incoming'.split()
FEAT='s1 s2 g1 g2 viaGoal goalIn viaCut cutIn viaLate lateIn viaStart startIn stepToStart firstIn'.split()
def tok(v):return ' '.join(map(str,v))

class Online:
    def __init__(self,mode,seed):
        self.mode=mode;self.rng=random.Random(seed)
        self.num=[0,0];self.s=[[0.]*len(FEAT) for _ in range(2)]
        self.at=0;self.stats=Counter();self.good=Counter()
    def weights(self):
        return [[4*x/(8+self.num[g]) for x in v] for g,v in enumerate(self.s)]
    def dump(self):
        data=dict(mode=self.mode,at=self.at,num=self.num,weights=self.weights(),sums=self.s,
            bins={str(k):[cnt,self.good[k]] for k,cnt in self.stats.items()})
        return json.dumps(data,sort_keys=True,separators=(',',':'))
    def bin(self,j):
        return (int(4*sum(j.risk)/j.n),int(10*j.n/j.free))
    def decide(self,j,explore):
        if self.mode=='select':
            b=self.bin(j)
            def score(m):
                return (self.good[b,m]+1+2*(self.good[None,m]+1)/(self.stats[None,m]+2))/(4+self.stats[b,m])
            pick=FIX[(self.at//3+1)%len(FIX)] if explore and self.at%3==2 else max(FIX,key=score)
            return pick,j.use[pick]
        if not sum(self.num):return 'linear',j.use['risk']
        weights=self.weights();longest=max(j.length)
        def key(i):
            g=j.risk[i]
            v=(1 if g else -1)*j.length[i]/longest+sum(w for w,x in zip(weights[g],j.x[i]) if x)
            return -g,-v
        return 'linear',(tuple(sorted(range(j.n),key=key)),'fix',())
    def update(self,j,r,pick,z):
        self.at+=1
        if self.mode=='select':
            for b in (self.bin(j),None):
                self.stats[b,pick]+=1;self.good[b,pick]+=r['first']
            return '',-1
        i=r['first_fail']
        if i<0 or r['first_exp']>=240000:return '',-1
        g=j.risk[i];controls=[k for k in z[:z.index(i)] if j.risk[k]==g][-8:]
        if not controls:return '',-1
        pool=controls+[i];label=i if self.mode=='learn' else self.rng.choice(pool)
        self.num[g]+=1
        others=[k for k in pool if k!=label]
        for d,x in enumerate(j.x[label]):
            self.s[g][d]+=x-sum(j.x[k][d] for k in others)/len(others)
        return tok(pool),label

class Rebased(Online):
    def decide(self,j,explore=False):
        if sum(self.num)==0:
            weights=self.weights();longest=max(j.length)
            def key(i):
                g=j.risk[i]
                return -g,-((1 if g else -1)*j.length[i]/longest+sum(w for w,x in zip(weights[g],j.x[i]) if x))
            return 'linear',(tuple(sorted(range(j.n),key=key)),'fix',())
        return super().decide(j,explore)

class Change(Rebased):
    def __init__(self,src,counts):
        super().__init__('learn',0)
        self.origin=src.weights();self.start=counts[:]
        self.num=counts[:];self.s=[[w*(n+8)/4 for w in a] for a,n in zip(self.origin,counts)]
    def weights(self):
        return [base if before==after else curr for before,after,base,curr in zip(self.start,self.num,self.origin,super().weights())]
