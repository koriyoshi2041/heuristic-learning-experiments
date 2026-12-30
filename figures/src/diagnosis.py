"""Replot the analytic upper bound and archive weights from the paired cache study."""
from pathlib import Path
import csv
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
out=P.parent/'plates'/'diagnosis'
with open(P/'bounds.csv') as f:
    bound=[r for r in csv.DictReader(f) if r['select']=='adaptive' and float(r['reusable_prior'])==2/3]
with open(P/'weights.csv') as f:
    obs=[r for r in csv.DictReader(f) if r['method']=='trust']
x=[1,2,4,6,8,12]
assert [int(r['k']) for r in bound]==[int(r['k']) for r in obs]==x
mpl.rcParams.update({'pdf.fonttype':42,'font.size':9,'font.sans-serif':['Arial','Liberation Sans','DejaVu Sans']})
fig,axes=plt.subplots(1,2,figsize=(6.74,2.20))
plt.subplots_adjust(left=.066,right=.978,bottom=.232,top=.80,wspace=.23)
blue='#095f82'
rust='#ae470f'
for i,a in enumerate(axes):
    a.set_title(['(a)  Detection accuracy', '(b)  Posterior weight on reuse'][i],loc='left',fontsize=9.9,weight='bold',pad=9)
    a.grid(axis='y',color='#dde5e9',lw=.6)
    a.set_axisbelow(True)
    a.spines[:].set_visible(False)
    a.set_xticks(x)
    a.set_xlim(.65,12.38)
    a.tick_params(length=0,pad=3)
    a.set_xlabel('Distinct inputs tested',fontsize=9.2)
    a.axvline(4,color='#becbd1',ls=(0,(3,3)),lw=.8)
a,b=axes
def points(ax,rows,key,c,m,ls='-'):
    ys=[100*float(r[key]) for r in rows]
    ax.plot(x,ys,color=c,marker=m,ms=4.4,ls=ls,lw=1.4)
a.set_yticks([60,70,80,90,100],['60','70','80','90','100%'])
a.set_ylim(58,101)
a.axhline(200/3,ls=(0,(4,2)),color='#162735',lw=1.2)
points(a,bound,'accuracy_upper',blue,'o')
a.text(6.25,94,'Upper bound',color=blue,ha='center')
a.text(4,79.2,'74.88%',ha='center',color=blue,weight='bold')
a.text(11.98,61.1,'Prior   66.67%',ha='right',color='#162735')
b.set_yticks([0,20,40,60,80],['0','20','40','60','80%'])
b.set_ylim(-3,84)
points(b,obs,'retained',blue,'o')
points(b,obs,'changed',rust,'s',(0,(3,2)))
b.text(5.4,72,'Same groups',color=blue,ha='center')
b.text(5.1,4,'New groups',color=rust,ha='center')
b.text(11.98,62.5,'75%',ha='right',color=blue,weight='bold')
b.text(11.98,16.0,'8%',ha='right',color=rust,weight='bold')
fig.savefig(out.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
fig.savefig(out.with_suffix('.png'),dpi=288)
