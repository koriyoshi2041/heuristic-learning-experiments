"""Move each grayscale image in a batch to the nearest integer center."""
import numpy as np

def move(z,i,j):
 r=np.arange(28)[None,:]
 a=r-np.reshape(i,(-1,1))
 b=r-np.reshape(j,(-1,1))
 return z[np.arange(len(z))[:,None,None],a.clip(0,27)[:,:,None],b.clip(0,27)[:,None,:]]*(((a>=0)&(a<28))[:,:,None]&((b>=0)&(b<28))[:,None,:])
def center(z):
 w=z.sum((1,2))
 iy=np.rint(14-((z.sum(2)*np.arange(28)).sum(1))/w).astype(int)
 ix=np.rint(14-((z.sum(1)*np.arange(28)).sum(1))/w).astype(int)
 return move(z,iy,ix)
