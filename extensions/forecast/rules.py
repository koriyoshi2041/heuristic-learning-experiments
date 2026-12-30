"""Packing with a length forecast, with optional protection against a short forecast."""
import heapq
class Policy:

 def __init__(self,c,n,mode):
  if mode=='Static':mode='D.20.6.40.0' if c==150 else 'D.20.0.40.50'
  if mode=='Clock':mode='C.20.640.40.0' if c==150 else 'C.22.240.40.50'
  self.c=c;self.n=n;self.mode=mode;self.used=0;self.t=0
  self.open={}
 def act(self,x):
  self.t+=1;left=self.n-self.t;mode=self.mode;c=self.c
  idx=self.used;best=-1e20;selected=c
  self.open[c]=[self.used]
  for r,indices in self.open.items():
   if r<x:continue
   i=indices[0];gap=r-x
   if mode=='BF':s=-gap
   elif mode=='FF':s=-i
   elif mode[0]=='D':
    _,limit,tolerance,target,pen=mode.split('.')
    limit,tolerance,target,pen=map(int,[limit,tolerance,target,pen])
    if gap<=tolerance:s=2000-10*gap
    elif gap<limit:s=-300-gap
    elif r==c:s=-200
    else:s=-abs(gap-target)-pen*len(self.open.get(gap,()))
   elif mode[0]=='C':
    _,limit,scale,target,pen=mode.split('.')
    limit,scale,target,pen=map(int,[limit,scale,target,pen])
    tolerance=min(limit,scale//(left+1))
    if gap<=tolerance:s=2000-10*gap
    elif gap<limit:s=-300-gap
    elif r==c:s=-200
    else:s=-abs(gap-target)-pen*len(self.open.get(gap,()))
   else:raise ValueError(mode)
   if s>best or (s==best and i<idx):idx=i;best=s;selected=r
  if selected==c:self.used+=1
  else:
   q=self.open[selected];heapq.heappop(q)
   if not q:del self.open[selected]
  if selected>x:heapq.heappush(self.open.setdefault(selected-x,[]),idx)
  return idx

class Reserve:
 def __init__(self,c,pred,mode):
  self.p=Policy(c,pred,'Static');self.mode=mode;self.pred=pred;self.c=c
 def act(self,x):
  p=self.p;left=self.pred-p.t
  if self.mode=='Static':return p.act(x)
  wb=self.c==100
  if self.mode=='Old':
   p.mode=('C.22.240.40.50' if wb else 'C.20.640.40.0') if left>0 else 'BF'
  else:
   slots=sum(len(z) for k,z in p.open.items() if 20<=k<self.c)
   tol=(0 if slots<19 else 1 if slots<27 else 2) if wb else (1 if slots<8 else 4 if slots<15 else 7)
   if self.mode=='Guard' and left>0:
    tol=max(tol,min(22 if wb else 20,(240 if wb else 640)//left))
   p.mode=f'D.22.{tol}.40.50' if wb else f'D.20.{tol}.40.0'
  return p.act(x)

def forecast_rule(capacity, expected_length, items, guarded=False):
    policy=Reserve(capacity,expected_length,'Guard' if guarded else 'Old')
    for x in items:
        yield policy.act(x)
