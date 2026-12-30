"""Draw the development comparison from two checked CSVs. No simulator needed."""
from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

D = Path(__file__).resolve().parent
OUT = D.parents[1] / "plates/tappaths"
def read(name):
    with open(D/name, newline='') as handle:
        return list(csv.DictReader(handle))

shots = read('shots.csv')
paths = read('paths.csv')
methods = ('prior','free','tap0.88')
def subset(rows,m):
    return [r for r in rows if r['method']==m]

def key(r):
    return r['table'], r['seed']
s = [subset(shots,m) for m in methods]
assert all(len(r)==len({key(t) for t in r})==89 for r in s)
assert all(list(map(key,rows))==list(map(key,s[0])) for rows in s[1:])
assert [sum(int(t['win']) for t in r) for r in s] == [27,30,89]
assert all(int(t['win'])==(float(t['error_cm'])<5.) for t in shots)
wins=np.array([[int(t['win']) for t in rr] for rr in s])
delta=wins[1]-wins[0]
assert ((delta==1).sum(),(delta==-1).sum())==(5,2)
remaining = np.array([[float(t['remaining_cm']) for t in rr] for rr in s])
assert (remaining[2] > remaining[0]).all() and (remaining[1] == remaining[0]).all()
assert round(float(np.median(remaining[2]-remaining[0])),2)==5.27

mpl.rcParams.update({'font.family':'Arial', 'pdf.fonttype':42, 'font.size':9.1})
ink = '#122C3C'
muted = ink
green = '#00675D'
line = '#D2DFE5'
rust = '#BC4C1F'
blue = '#155F8C'
W,H=478.8,152.
fig = plt.figure(figsize=(W/72,H/72))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(0,H))
ax.axis('off')

def text(x,y,t,size=9.1,color=ink,bold=False,align='left'):
    ax.text(x,y,t,ha=align,va='center',size=size,color=color,
            weight='bold' if bold else 'regular',zorder=8)

def segment(x1,x2,y1,y2,color=line,width=.6,style='solid',z=1):
    ax.plot([x1,x2],[y1,y2],color=color,linewidth=width,linestyle=style,
            solid_capstyle='butt',zorder=z)

def swarm(vals,spacing=2.85):
    """Use only vertical displacement to separate neighboring points."""
    history, ys = [], []
    for x in sorted(vals):
        history = [(a,b) for a,b in history if x-a < spacing]
        candidates = [0.]
        for a,b in history:
            h = np.sqrt(max(0.,spacing**2 - (x-a)**2))
            candidates.extend([b+h,b-h])
        best = min((y for y in candidates if all((x-a)**2+(y-b)**2>=spacing**2-1e-7
                   for a,b in history)), key=abs)
        history.append((x,best))
        ys.append(best)
    assert np.max(np.abs(ys))<16, np.max(np.abs(ys))
    return np.array(ys)

x0,scale = 76.,2.2
origin,span = 286.,12.0
gx = x0+float(paths[0]['goal_cm'])*scale
text(1,144,'(a)  Puck trajectory',10.5,bold=True)
text(285,144,'(b)  Final error (cm)',10.5,bold=True)
text(461,144,'Hits',10.5,color=ink,bold=True,align='center')
segment(272,272,15,150)
ax.add_patch(Rectangle((origin,16),5*span,116,color='#E7F4F1',lw=0,zorder=0))
for d in [0,2,4,5,6,8,10,12]:
    x=origin+d*span
    if d==5:
        segment(x,x,16,132,green,.86,(0,(2.5,1.5)))
    else:
        segment(x,x,16,132,line,.42)
    text(x,7,str(d),9.1,color=green if d==5 else muted,align='center',bold=d==5)
for y in (94,55):
    segment(1,266,y,y)
    segment(origin,477,y,y)
for i,(m,y,title) in enumerate(zip(methods,(113,74,35),
                  ('Original','Wider limits','Tap ×0.88'))):
    rows=subset(paths,m)
    one=next(r for r in s[i] if key(r)==key(rows[0]))
    assert len(rows)==51 and [int(r['step']) for r in rows]==list(range(51))
    n=int(one['reaim_step'])
    assert rows[n+1]['phase']=='strike' and rows[n]['phase']=='reset'
    assert round(float(one['remaining_cm']),1)==[51.4,51.4,55.6][i]
    x=x0+scale*np.array([float(t['forward_cm']) for t in rows])
    z=y+scale*np.array([float(t['side_cm']) for t in rows])
    win=int(one['win'])
    text(1,y,title,9.4,bold=True)
    ax.add_patch(Circle((gx,y),5*scale,fc='#E7F4F1',ec=green,lw=.75,zorder=2))
    segment(x0,gx,y,y,'#A9BBC3',.55,(0,(1.7,1.7)),z=3)
    ax.plot(x[:n+1],z[:n+1],color=muted,lw=1.4,zorder=4)
    ax.plot(x[n:],z[n:],color=blue,lw=1.55,zorder=4)
    ax.plot([x0],[y],'o',mfc='white',mec=muted,ms=4.5,mew=1.,zorder=6)
    ax.plot([x[n]],[z[n]],'D',mfc=ink,mec='white',ms=4.9,mew=.65,zorder=6)
    ax.plot(gx,y,'+',ms=4.6,color=green,mew=.9,zorder=5)
    ax.plot(x[-1],z[-1],'o' if win else 'X',mfc=green if win else rust,mec='white',
            mew=.5,ms=5.7,zorder=6)
    vals=sorted([float(t['error_cm']) for t in s[i]])
    xx=origin+span*np.array(vals)
    yy=y+swarm(xx)
    for ok,shape,color,size in [(True,'o',green,2.55),(False,'x',rust,2.7)]:
        mask=np.array(vals)<5 if ok else np.array(vals)>=5
        ax.scatter(xx[mask],yy[mask],s=size**2,marker=shape,c=color,lw=0 if ok else .75,zorder=5)
    text(461,y,str(sum(int(t['win']) for t in s[i])),11,green,True,align='center')
ax.plot(4,7,'D',mfc=ink,mec='none',ms=4)
text(12,7,'Re-aim',color=muted)
ax.plot(68,7,'X',mfc=rust,mec='none',ms=5)
text(76,7,'Miss',color=muted)
ax.plot(113,7,'o',mfc=green,mec='none',ms=4)
text(121,7,'Hit',color=muted)
segment(210,210+10*scale,7,7,ink,1.2)
text(237,7,'10 cm',9.1,color=muted,align='left')
fig.savefig(OUT.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
fig.savefig(OUT.with_suffix('.png'),dpi=280)
