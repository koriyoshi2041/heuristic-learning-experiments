"""Rebuild every reward, default change, cost and recovery from the compressed actions."""
from pathlib import Path
import numpy as np
import sys,csv,itertools,collections
T=3072
t=np.arange(1,T+1)
alphabet=np.full(256,99,dtype=np.int8)
alphabet[list(b'0123456789ABCDEFGH')]=np.arange(18)
def decode(st): return np.frombuffer(st.encode('ascii'),dtype=np.uint8)
def first(test):
    return int(test.argmax()+1) if test.any() else len(test)+1
def recovery(test,n):
    x=np.empty(len(test)+1,dtype=np.int16);x[0]=0
    np.cumsum(test,out=x[1:])
    return 31+first((x[32:]-x[:-32])>=n)
def write(f,rows):
    it=iter(rows)
    r=next(it)
    out=csv.DictWriter(f,list(r))
    out.writeheader();out.writerow(r);out.writerows(it)
def output(base,history,curves):
    streams=csv.DictReader(open(base/'paths.csv'))
    batches=itertools.groupby(streams,key=lambda x:int(x['seed']))
    schema=None;num=0
    for w in csv.DictReader(open(base/'worlds.csv')):
        s,i=next(batches); mild=int(base.name=='mild')
        assert s==int(w['seed'])
        start,A,B=map(int,(w['change'],w['old'],w['up']))
        assert 769<=start<=1792 and A!=B
        past=decode(w['warm01'])-48
        assert len(past)==1536 and max(past)<=1
        hits=past.reshape(-1,3).sum(axis=0)
        assert hits.argmax()==A
        history.append(dict(seed=s,old=A,up=B,change=start,clicks0=hits[0],clicks1=hits[1],clicks2=hits[2],
            old_clicks=past.sum(),old_regret=204.8))
        d=(decode(w['deciles'])-48).reshape(T,3);assert d.max()<=9
        st=start-1
        k=T-st
        data={(r['world'],r['method']):r for r in i}
        if schema is None: schema=list(data)
        assert list(data)==schema
        original={}; paired={}
        for (env,m),row in data.items():
            z=alphabet[decode(row['steps'])]
            assert len(z)==T and z.max()<18
            r=z//9;a=z%9//3;after=z%3
            g=np.empty_like(after);g[0]=int(row['g0']);g[1:]=after[:-1]
            probe=a!=g
            if m in {'Open','Freeze','Work','Posterior','Guard','Ask','Other','Ask2','Cycle','Random','Burst','RandomBlind','CycleBlind','VarRandom','VarCycle','Follow','Quota'}:
                assert a[0]==g[0]==A
            if m in {'Cycle','Random','Burst','RandomBlind','CycleBlind','VarRandom','VarCycle','Follow','Quota'}:
                assert (probe.reshape(-1,192).sum(axis=1)==8).all()
            if m in {'Cycle','CycleBlind','VarCycle'}: assert np.array_equal(probe,t%24==0)
            if m=='Random': paired[env]=probe
            if m in {'RandomBlind','VarRandom'}: assert np.array_equal(probe,paired[env])
            if m in {'Work','Freeze','Guard'}: assert not probe.any()
            if m=='Freeze': assert (g==A).all() and (after==A).all()
            # Deciles come from an independent RNG stream invisible to the policy.
            current=d[t-1,a]
            normal=current<np.where(a==A,5,3)
            changed=A if env=='visible' else B
            expect=normal.copy()
            if env!='stable':
                idx=(t>=start)&(a==changed)
                expect[idx]=current[idx]<(1+mild if env=='visible' else 7-mild)
            assert np.array_equal(r,expect)
            contact=first(a[st:]==changed)
            diff=first((normal!=expect)[st:])
            if env=='stable':original[m]=(z,a)
            else:
                ss,sa=original[m];stop=st+diff-1
                assert contact<=diff and np.array_equal(z[:stop],ss[:stop])
                assert np.array_equal(a[:stop+1],sa[:stop+1])
                if diff<=k: assert (ss[stop]//9)!=r[stop]
            def units(x):
                loss=2*(x!=A).astype(np.int8)
                if env=='hidden':loss[st:]=(4-mild)*(x[st:]!=B)-2*(x[st:]==A)
                if env=='visible':loss[st:]=(2-mild)*(x[st:]==A)
                return loss
            regret=units(a); ug=units(g); un=units(after)
            prior=ug==0;good=un==0
            wrong=prior & ~good
            # First incorrect revision, censor at environment boundary.
            if wrong.any():
                fault=int(wrong.argmax())
                end=st if env!='stable' and fault<st else T
                repair=first(good[fault+1:end])
                repaired=int(repair<end-fault)
            else: repair=repaired=''
            if env!='stable':
                detect=first((~prior&good)[st:])
                default32=recovery(good[st:],32)
                play28=recovery(regret[st:]==0,28)
                adapt=dict(post_budget=k,contact=contact,contact_miss=int(contact>k),different=diff,diff_miss=int(diff>k),
                    already_right=int(prior[st]),detect=detect,detect_miss=int(detect>k),detect128=int(detect<=128),
                    detect512=int(detect<=512),default32=default32,default32_miss=int(default32>k),
                    default128=int(default32<=128),default512=int(default32<=512),
                    actual28=play28,actual28_miss=int(play28>k),actual128=int(play28<=128),actual512=int(play28<=512),
                    identical=int(np.array_equal(z,original[m][0])),exposures_before_decision=int((a[st:st+detect]==changed).sum()))
            else:
                adapt=dict.fromkeys('post_budget contact contact_miss different diff_miss already_right detect detect_miss detect128 detect512 default32 default32_miss default128 default512 actual28 actual28_miss actual128 actual512 identical exposures_before_decision'.split(),'')
            if env=='hidden':assert not ((a[st:]==B)&(a[st:]==A)).any()
            cum=regret.cumsum()
            curves[env,m]+=cum
            missed=int(((a!=A)&probe).sum())
            yield dict(seed=s,world=env,method=m,change=start,old=A,up=B,g0=g[0],a0=a[0],start_old=int(a[0]==A),
                    loss=regret.sum()/10,clicks=r.sum(),before=regret[:st].sum()/10,after=regret[st:].sum()/10,
                    checks=probe.sum(),check_loss=regret[probe].sum()/10,work_loss=regret[~probe].sum()/10,
                    default_loss=ug.sum()/10,first_check=first(probe),use_old=(a==A).sum(),
                    false=int(wrong.any()),false_count=wrong.sum(),repair=repair,repaired=repaired,
                    last_right=int(good[-1]),switches=(after!=g).sum(),**adapt)
        num+=1
    assert next(batches,None) is None
    print(base,num,'seeds, all feedback and matched prefixes checked')
if __name__=='__main__':
    for folder in sys.argv[1:]:
        base=Path(folder)
        history=[]
        curves=collections.defaultdict(lambda:np.zeros(T,dtype=np.int64))
        with open(base/'runs.csv','w') as f: write(f,output(base,history,curves))
        with open(base/'history.csv','w') as f:write(f,history)
        with open(base/'curves.csv','w') as f:
            cs=csv.writer(f);cs.writerow(['world','method','t','loss'])
            for (e,m),values in curves.items():
                for n in (0,1,2,4,8,16,*range(32,T+1,32)):cs.writerow([e,m,n,values[n-1]/(10*len(history)) if n else 0])
