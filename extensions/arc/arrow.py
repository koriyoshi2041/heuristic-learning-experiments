"""Search and verify an arrow path using any equally spaced snapshots."""
import numpy as np
from scipy import ndimage as nd

def need(b):
    if not b:raise ValueError

def mode(a):return np.bincount(a.ravel()).argmax()

def parts(mask,d=4):
    lab,n=nd.label(mask,structure=np.ones((3,3)) if d==8 else None)
    return [(s[0].start,s[1].start,lab[s]==i+1) for i,s in enumerate(nd.find_objects(lab))]

def arrow_steps(a):
    cuts=np.flatnonzero((a==a[:1]).all(0)&(a[0]!=mode(a)))
    w=cuts[0] if len(cuts) else a.shape[1]
    need(w>=3 and (np.diff(cuts)==w+1).all())
    frames=[a[:,i:i+w] for i in range(0,a.shape[1],w+1)]
    a=frames[0];bg=mode(a);ink,=set(a.ravel())-{bg}
    pts=set(zip(*np.nonzero(a!=bg)));need(4<=len(pts)<=24)
    (r,c,m),=[t for t in parts(a!=bg,8) if t[2].sum()>=3]
    arrow={(y+r,x+c) for y,x in zip(*np.nonzero(m))}
    food=pts-arrow;need(food and len(food)%len(frames)==0)
    step=len(food)//len(frames);budget=4096
    def trace(y,x,v,u,targets,path):
        nonlocal budget
        budget-=1;need(budget>0)
        depth=len(path)
        image=np.full_like(a,bg)
        for i,j in targets:image[i,j]=ink
        for f,g in rel:
            i,j=y-f*v+g*u,x-f*u-g*v
            if not (0<=i<len(a) and 0<=j<w):return
            image[i,j]=ink
        if depth<len(food) and depth%step==0 and not np.array_equal(image,frames[depth//step]):return
        path=path+[(y,x,image)]
        if not targets:return path
        moves=[]
        for dy,dx in [(v,u),(-u,v),(u,-v)]:
            line=[i for i in range(1,max(a.shape)) if (y+i*dy,x+i*dx) in targets]
            if line:moves.append((line[0],dy,dx))
        for d,dy,dx in moves:
            p,q=y+d*dy,x+d*dx
            found=trace(p,q,dy,dx,targets-{(p,q)},path)
            if found:return found
            if (dy,dx)==(v,u):break
    for y,x in sorted(arrow):
        for dy,dx in [(-1,0),(1,0),(0,-1),(0,1)]:
            rel=[((y-r)*dy+(x-c)*dx,(x-c)*dy-(y-r)*dx) for r,c in arrow]
            if min(i for i,j in rel)<0 or sum(i==0 for i,j in rel)!=1 or sum(j for i,j in rel)!=0:continue
            if not any((i-y)*dx==(j-x)*dy and (i-y)*dy+(j-x)*dx>0 for i,j in food):continue
            ans=trace(y,x,dy,dx,food,[])
            if ans:return step,ans
    raise ValueError
def follow_food(a):return arrow_steps(a)[1][-1][-1]
