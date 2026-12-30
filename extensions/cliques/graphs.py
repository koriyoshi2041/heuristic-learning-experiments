"""Generate a matched graph and pack it as solver input."""
import random

def planted(seed,mixture,n=620,k=23,p=.64):
 # Pair the outside graph and random permutations across all degrees of variation.
 rng=random.Random(seed);members=set(rng.sample(range(n),k));other=sorted(set(range(n))-members)
 rho=((n-1)*p-k+1)/(n-k)
 rows=[bytearray(i//8+1) for i in range(n)]
 def link(i,j):
  a,b=max(i,j),min(i,j)
  rows[a][b//8]|=128>>(b%8)
 for i in members:
  for j in members:
   if i<j:link(i,j)
 for i in other:
  for j in other:
   if i<j and rng.random()<p:link(i,j)
 for i in other:
  order=sorted(members);rng.shuffle(order)
  mask=rng.random();d0=int(rho*k+rng.random());d1=sum(rng.random()<rho for _ in range(k))
  for v in order[:d1 if mask<mixture else d0]:link(i,v)
 return n,rows,members
def pack(g):
 n,rows,_=g
 m=sum(b.bit_count() for l in rows for b in l)
 return f'{n} {m}\n'.encode()+b''.join(rows)


def linked(rows,i,j):
    i,j=max(i,j),min(i,j)
    return bool(rows[i][j//8] & (128 >> (j%8)))
