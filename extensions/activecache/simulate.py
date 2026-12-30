"""Single-observation cache study. Optional full simulation with NumPy."""
import csv
from pathlib import Path
from functools import lru_cache
import numpy as np
from workload import cases, FEATURES

LAB=Path(__file__).resolve().parent
OLD=np.loadtxt(LAB/'past.csv',delimiter=',',skiprows=1,usecols=(1,2),dtype=int)
label=(OLD[:,0]>OLD[:,1]).astype(int)
cost=np.array([(OLD[label==y,0]-OLD[label==y,1]).mean() for y in (0,1)])
threshold=[]
for a in (0,1):
    threshold.append(min((int(np.sum(((OLD[:,a]<=t)^bool(rev))!=label)),t,rev) for t in range(129) for rev in (0,1)))
print('legacy cost gaps, thresholds',cost,threshold,flush=True)
# Rows are hypotheses, columns are inputs. Old direction hidden.
H=np.array([[x[j]^d for x in FEATURES] for j in [2,0,1,3] for d in (0,1)])
worlds=['r+','r-','p+','p-','q+','q-','s+','s-']
weights=np.array([3,3]+[1]*6)/12
prior={'old':(3,3,1,1,1,1,1,1),'flat':(1,)*8,'r':(1,1)+(0,)*6}
# Each hypothesis assigns P(B wins) = .8 or .2; binary Bayes update.
prob=.2+.6*H
utility=cost[0]+(cost[1]-cost[0])*prob
def update(w,x,y):
    return tuple(t*(4 if p==y else 1) for t,p in zip(w,H[:,x].tolist()))
@lru_cache(None)
def policy(w):
    return tuple(int(t>0) for t in np.array(w)@utility)
@lru_cache(None)
def rank(w):
    # Cost reduction relative to A after both possible observations, integrated over their probabilities.
    z=np.array(w)/sum(w)
    plus=(prob.T*z)@utility
    minus=((1-prob).T*z)@utility
    value=(np.maximum(0,plus)+np.maximum(0,minus)).mean(axis=1)
    uncertainty=-np.abs(z@prob-.5)
    return np.round(value,12).tolist(),np.round(uncertainty,12).tolist()
def observe(x,raw):
    _,u,_,potential=raw
    return [potential[int(u<(.85 if h else .15))] for h in H[:,x]]
def pair(w,x,ab):
    return update(w,x,int(ab[0]>ab[1]))
def natural(w,x,ab,a):
    _,t,b=threshold[a]
    return update(w,x,int((ab[a]<=t)^bool(b)))
def csvfile(path,cols,rows):
    with open(path,'w') as f:
        a=csv.writer(f);a.writerow(cols.split());a.writerows(rows)
N=768
@lru_cache(None)
def order(w):
    # A pure disagreement rule. No hidden tasks passed to this routine.
    z=np.array(w)/sum(w)
    return (-np.abs(z@prob-.5)).round(12).tolist()
newmethods=['arrival','choose','only3','static','A']
def work(menu,obs,how):
    q=menu[:8]
    w=prior['old']
    paid=0
    seq=[];result=[]
    while q:
        t=len(seq)
        if how=='static' and t==2:
            q.sort(key=lambda x:-order(w)[x])
        if (how=='choose' and 2<=t<6) or (how=='only3' and t==2):
            x=max(q,key=order(w).__getitem__)
        else:x=q[0]
        q.remove(x)
        a=0 if how=='A' else policy(w)[x]
        paid+=obs[x][a]
        w=natural(w,x,obs[x],a)
        seq.append(x)
        if len(seq) in (6,8):
            result.append((policy(w),paid,seq[:]))
    return result
def follow(seed,idx):
    masks=np.empty((N,8,len(newmethods),2,16),dtype=np.int8)
    bills=np.empty(masks.shape[:-1],dtype=np.int16)
    left=np.empty((N,16))
    records=[];seen=set()
    for s in range(N):
        bank=list(cases(seed+s,16))
        menu=[r[0] for r in bank]
        for r in bank:
            assert r[2] not in seen
            seen.add(r[2])
        left[s]=[int(x in menu[8:]) for x in range(16)]
        table={row[0]:observe(row[0],row) for row in bank}
        for e in range(8):
            obs={x:v[e] for x,v in table.items()}
            for k,name in enumerate(newmethods):
                for j,(rule,c,path) in enumerate(work(menu,obs,name)):
                    masks[s,e,k,j]=rule
                    bills[s,e,k,j]=c
                    records.append([s,worlds[e],name,len(path),''.join(format(x,'x') for x in path),c,sum(b<<t for t,b in enumerate(rule))])
    target=Path(f'replay{idx}');target.mkdir(exist_ok=True)
    csvfile(target/'choices.csv','stream world method budget order_hex paid mask',records)
    hold=np.zeros((8,16,2))
    for item in cases(seed+10000,8192):
        assert item[2] not in seen
        seen.add(item[2])
        hold[:,item[0]]+=np.asarray(observe(item[0],item))/512
    csvfile(target/'holdout.csv','world x A B',([worlds[e],x,*hold[e,x]] for e in range(8) for x in range(16)))
    val=hold[None,:,None,None,:,0]+(hold[None,:,None,None,:,1]-hold[None,:,None,None,:,0])*masks
    allv=val.mean(axis=-1)
    unseen=(val*left[:,None,None,None,:]).sum(axis=-1)/8
    total=allv*16+bills
    streams={'all':weights,'old':np.array([1.,0]+[0]*6),'reverse':np.array([0.,1]+[0]*6),'moved':np.array([0,0]+[1/6]*6)}
    for j,t in enumerate(worlds[2:]): streams[t]=np.eye(8)[j+2]
    rng=np.random.default_rng(10017200+idx)
    draws=rng.multinomial(N,np.ones(N)/N,size=4000)/N
    summary=[]
    for env,p in streams.items():
        for h in (0,1):
            def avg(arr):return np.einsum('ijk,j->ik',arr[:,:,:,h],p)
            u,a,b,t=map(avg,(unseen,allv,bills,total))
            for j,n in enumerate(newmethods):
                d=u[:,0]-u[:,j]
                l,hi=np.quantile(draws@d,[.025,.975])
                summary.append((env,n,6+2*h,u[:,j].mean(),a[:,j].mean(),b[:,j].mean(),t[:,j].mean(),d.mean(),l,hi))
                if env=='all' or (env in ('old','moved','reverse') and j==1 and h==0):
                    print(env,n,*[round(v,3) for v in summary[-1][2:]],flush=True)
    csvfile(target/'summary.csv','world method budget unseen all paid total16 saved_unseen_vs_arrival lo hi',summary)
if __name__=='__main__':
    for j,seed in enumerate([85340000,86450000],1):follow(seed,j)
