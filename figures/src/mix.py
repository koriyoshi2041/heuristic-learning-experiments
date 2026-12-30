"""Post hoc reweighting of existing conditions. No policy training or new trajectories."""
from pathlib import Path
import csv,sys
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
src=P/'mix'
if len(sys.argv)>1: src=Path(sys.argv[1])
def rows(name):
    with open(src/(name+'.csv')) as f: return list(csv.DictReader(f))
def collect(records,keys,conditions,policies):
    ids=sorted(set(k for k,c,p in records))
    assert len(ids)==keys
    return np.array([[[records[k,c,p] for p in policies] for c in conditions] for k in ids])
pen={(r['seed'],r['mu'],r['role']):float(r['full']) for r in rows('pen_actions')}
pen.update({(r['seed'],r['mu'],'sense'):float(r['full']) for r in rows('pen_choice')})
pen=collect(pen,128,['1','2'],['sense','normal','grip'])
push={(r['station']+'_'+r['j'],r['ms'],r['method']):float(r['end']) for r in rows('delay')}
# Group whole workstations before resampling.
sites={k.split('_')[0] for k,c,p in push}
agg={(s,c,p):np.mean([v for (k,d,m),v in push.items() if k.split('_')[0]==s and d==c and m==p]) for s in sites for c in ['0','40'] for p in ['sense','off','fixed','always']}
push=collect(agg,20,['0','40'],['sense','off','fixed','always'])
assert np.allclose(pen.sum(axis=0),[[108,109,97],[23,0,26]])
assert np.allclose(480*push.mean(axis=0),[[475,475,471,54],[474,227,466,474]])
x=np.linspace(0,1,201)
def contrast(m):
    v=m[:,0,:,None]*(1-x)+m[:,1,:,None]*x
    return 100*(v[:,0,:]-v[:,1:,:].max(axis=1))
rng=np.random.default_rng(20261229)
mpl.rcParams.update({'font.size':9.1,'font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],'pdf.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(6.74,2.22))
fig.subplots_adjust(left=.098,right=.968,top=.837,bottom=.228,wspace=.155)
with (P/'mix.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['task','share','point','lo','hi'])
    for i,(a,d) in enumerate(zip(axes,[pen,push])):
        n=len(d)
        point=contrast(d.mean(axis=0,keepdims=True))[0]
        sims=[]
        for j in range(40):
            mult=rng.multinomial(n,[1/n]*n,size=500)
            sims.append(contrast((mult@d.reshape(n,-1)/n).reshape(500,*d.shape[1:])))
        lo,hi=np.quantile(np.vstack(sims),[.025,.975],axis=0)
        print(i,point[100],lo[100],hi[100])
        assert np.isclose(point[100],[3.125,1.25][i])
        for row in zip(x,point,lo,hi):
            w.writerow([['pen','push'][i],*[round(v,6) for v in row]])
        a.set_title(['(a)  Pen rotation','(b)  Block handoff'][i],loc='left',fontsize=10,fontweight='bold',pad=6)
        a.grid(axis='y',lw=.55,color='#d8e2e8')
        a.set_axisbelow(True)
        a.fill_between(100*x,lo,hi,color='#cee4ec',lw=0)
        a.axhline(0,color='#495158',lw=.9)
        a.axvline(50,color='#8e999f',ls=(0,(3,2)),lw=.7)
        a.plot(100*x,point,color='#095f82',lw=1.7)
        a.scatter([50],[point[100]],s=20,color='#095f82',zorder=4)
        a.annotate(['+3.13','+1.25'][i],(50,point[100]),xytext=(8,5), textcoords='offset points',color='#095f82',weight='bold',fontsize=8.7)
        a.set_xlim(0,100)
        a.set_xticks([0,25,50,75,100],['0','25','50','75','100%'])
        a.set_ylim(-8,12)
        a.set_yticks(range(-8,13,4))
        a.tick_params(length=0,pad=3)
        a.spines[:].set_visible(False)
        a.set_xlabel(['Share with doubled hand–pen friction','Share with 40 ms delay'][i],fontsize=9,labelpad=3)
axes[0].set_ylabel('Gain over best fixed choice (pp)',fontsize=9.1)
for ext in ('pdf','png'):
    fig.savefig(P.parent/'plates'/('mix.'+ext),dpi=288,**({'metadata':{'CreationDate':None,'ModDate':None}} if ext=='pdf' else {}))
