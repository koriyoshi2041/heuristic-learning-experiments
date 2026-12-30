"""IPC 2000 typed Blocks. Normalize block IDs by depth in the unique goal tower."""
import re,sys,heapq,csv,json,time,itertools,collections,random
from pathlib import Path

def read(i):
    a,b=Path(f'pddl/instance-{i}.pddl').read_text().upper().split('(:GOAL')
    names=re.search(r'\(:OBJECTS(.*?)-',a,re.S)[1].split()
    def links(t):return dict(re.findall(r'\(ON\s+(\w+)\s+(\w+)\)',t))
    goal=links(b);above={v:k for k,v in goal.items()}
    base,=set(names)-goal.keys()
    labels=[base]
    while labels[-1] in above:labels.append(above[labels[-1]])
    assert sorted(labels)==sorted(names) and len(above)==len(goal)==len(names)-1
    init=links(a)
    return labels,tuple(labels.index(init[x]) if x in init else -1 for x in labels)

def prefix(s):
    i=0
    while i<len(s) and s[i]==i-1:i+=1
    return i
def violated(s):
    q=prefix(s)
    return {b for b in range(max(1,q),len(s)) if s[b]==b-1}
def extra(s,q):
    # b must leave before a lower-ranked ancestor can be handled.
    a=0
    for b in range(q,len(s)):
        y=s[b]
        while y>b:y=s[y]
        if y>=0:a+=1
    return a
def step(s,b,t):
    return s[:b]+(t,)+s[b+1:]
def moves(s,q):
    # Constructive move dominance and final-or-table restriction in BOTH A*s.
    occupied=set(s)
    if q not in occupied and (not q or q-1 not in occupied):
        yield q,q-1
        return
    for b in range(q,len(s)):
        if s[b]!=-1 and b not in occupied:yield b,-1

def search(s,tight=False,cap=2500):
    n=len(s);h=[];tick=itertools.count();parent={s:None};dist={s:0}
    def add(u,g):
        q=prefix(u);v=n-q+(extra(u,q) if tight else 0)
        heapq.heappush(h,(v+g,v,next(tick),q,u))
    add(s,0);used=0
    while h:
        f,v,_,q,u=heapq.heappop(h)
        g=f-v
        if dist[u]<g:continue
        if q==n:
            path=[]
            while parent[u]:
                u,b,t=parent[u];path.append((b,t))
            return path[::-1],used
        if used==cap:break
        used+=1
        for b,t in moves(u,q):
            w=step(u,b,t)
            if dist.get(w,10**6)>g+1:
                parent[w]=(u,b,t);dist[w]=g+1;add(w,g+1)
    return None,used
def greedy(s,rng=None,protect=False):
    # GN1 style random valid temporary move if no constructive move.
    # Directed version clears only blockers of the next tower placement.
    p=[]
    while (q:=prefix(s))<len(s):
        cand=list(moves(s,q))
        if rng:
            b,t=rng.choice(cand)
        elif len(cand)==1:b,t=cand[0]
        else:
            above={a:b for b,a in enumerate(s) if a!=-1}
            b=q if q in above else q-1
            while b in above:b=above[b]
            t=-1
        if protect and b>0 and s[b]==b-1:return None,len(p)
        p.append((b,t));s=step(s,b,t)
    return p,len(p)

def restarts(s,i):
    runs=[greedy(s,random.Random(20311+i+257*j)) for j in range(4)]
    return min(runs,key=lambda a:a[1])[0],sum(x[1] for x in runs)

def literals(labels,s,p):
    out=[]
    for b,t in p:
        l=labels[b]
        out.append('pick-up '+l if s[b]==-1 else 'unstack '+l+' '+labels[s[b]])
        out.append('put-down '+l if t==-1 else 'stack '+l+' '+labels[t])
        s=step(s,b,t)
    return out

def full(s):
    c=set(range(len(s)))-set(s)
    for b in c:
        for t in (c-{b})|{-1}:
            if t!=s[b]:yield step(s,b,t)

def small(n):
    goal=tuple(range(-1,n-1))
    def reach(monotone):
        d={goal:0};fq=collections.deque([goal])
        while fq:
            u=fq.popleft()
            for v in full(u):
                # reverse edge. Refuse if a predecessor had a correct ON that was lost.
                if v in d:continue
                if monotone and any(v[i]==i-1 and u[i]!=i-1 for i in range(1,n)):continue
                d[v]=d[u]+1;fq.append(v)
        return d
    d=reach(False);m=reach(True)
    for s,v in d.items():
        assert (s not in m)==bool(violated(s)),(s,violated(s))
        assert s not in m or v==m[s]
        assert v==len(s)-prefix(s)+extra(s,prefix(s)),(s,v,extra(s,prefix(s)))
        assert greedy(s)[1]==v,(s,v,greedy(s))
        assert search(s,True)[1]==v
    print(n,len(d),len(m),len(d)-len(m),sum(d.values()))
def bench(split,ids):
    with open(split+'.csv','w') as f,open(split+'.jsonl','w') as store:
        wr=csv.writer(f);wr.writerow('id n broken satisfied name win work macros opt cpu_us'.split())
        for i in ids:
            names,s=read(i)
            v=violated(s);q=prefix(s);opt=len(s)-q+extra(s,q)
            configs={'lock':lambda:greedy(s,protect=True),'gn1':lambda:greedy(s,random.Random(20311+i)),
                     'gn4':lambda:restarts(s,i),'directed':lambda:greedy(s),'anchored':lambda:search(s),'order':lambda:search(s,True)}
            for tag,run in configs.items():
                t=time.process_time_ns()
                p,k=run()
                elapsed=(time.process_time_ns()-t)/1e3
                if p is not None:
                    assert len(p)>=opt and (tag in ('gn1','gn4') or len(p)==opt)
                    print(json.dumps([i,tag,literals(names,s,p)]),file=store)
                if tag=='lock':assert (p is None)==bool(v)
                wr.writerow([i,len(s),len(v),len(v)+max(0,q-1),tag,int(p!=None),k,len(p) if p!=None else -1,opt,elapsed])
    rows=list(csv.DictReader(open(split+'.csv')))
    for tag in configs:
        x=[r for r in rows if r['name']==tag];w=[r for r in x if int(r['win'])]
        print(tag,len(w),len(x),sum(int(r['macros'])==int(r['opt']) for r in w),sum(int(r['work']) for r in x),sum(int(r['macros']) for r in w),round(sum(float(r['cpu_us']) for r in x)/1e6,4))
    print('locked',collections.Counter(('must' if int(r['broken']) else 'safe' if int(r['satisfied']) else 'empty') for r in x))
if __name__=='__main__':
    dev=[1,2,4,8,11,21,31,41,52,61,72,81,92,102]
    if sys.argv[1]=='small':
        for n in range(2,7):small(n)
    else:bench('evaluate',[i for i in range(1,103) if i not in dev])
