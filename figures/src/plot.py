"""Plot the final, already collected 512 streams. Optional argument: equal/ data directory."""
from pathlib import Path
import csv,sys,shutil
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
out=P.parent/'plates'/'reconsider'
keys='seed method post_budget contact contact_miss actual28 actual28_miss'.split()
if len(sys.argv)>1:
    source=Path(sys.argv[1])
    with open(source/'runs.csv') as runs, open(P/'checkpoints.csv','w') as dest:
        w=csv.DictWriter(dest,keys,extrasaction='ignore',lineterminator='\n')
        w.writeheader()
        for row in csv.DictReader(runs):
            if row['world']=='hidden' and row['method'] in ['CycleBlind','Cycle']: w.writerow(row)
    shutil.copy(source/'twin_summary.csv',P/'followup.csv')
with open(P/'checkpoints.csv') as f: rows=list(csv.DictReader(f))
mpl.rcParams.update({'pdf.fonttype':42,'font.size':8.2})
fig,axes=plt.subplots(1,2,figsize=(6.74,2.29))
plt.subplots_adjust(left=.067,right=.971,bottom=.238,top=.73,wspace=.225)
for i,(key,limit,title) in enumerate([('contact',192,'First display of the new winner'),('actual28',1200,'Sustained use of the new winner')]):
    ax=axes[i]
    ax.set_title('('+('ab'[i])+')  '+title,fontsize=9.2,fontweight='bold',loc='left',pad=7)
    for m,color,style,label in [('CycleBlind','#b25014',(0,(3,1.8)),'Random check'),('Cycle','#095f82','solid','Feedback-guided check')]:
        data=[r for r in rows if r['method']==m]
        assert len(data)==len({r['seed'] for r in data})==512
        assert all(int(r['post_budget'])>=limit for r in data)
        assert sum(int(r[key+'_miss']) for r in data)==int(m=='CycleBlind' and i==1)*2
        x=np.array([int(r[key]) for r in data])
        print(m,key,x.mean())
        times=np.arange(limit+1)
        ax.step(times,np.searchsorted(np.sort(x),times,side='right')/512*100,where='post',lw=1.65,color=color,ls=style,label=label)
    ax.set_ylim(-1.4,102)
    ax.set_xlim(0,limit)
    ax.set_yticks([0,25,50,75,100],['0','25','50','75','100%'])
    ax.set_xticks(np.linspace(0,limit,5))
    ax.tick_params(labelsize=8.2,length=0,pad=3)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#d5e0e4',lw=.55)
    ax.spines[:].set_visible(False)
    ax.set_xlabel('Displays since the change',labelpad=4,fontsize=8.5)
handles,labs=axes[0].get_legend_handles_labels()
fig.legend(handles[::-1],labs[::-1],loc='upper center',ncol=2,fontsize=8.5,handlelength=2.8,frameon=False,bbox_to_anchor=(.52,1.035))
fig.savefig(out.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
fig.savefig(out.with_suffix('.png'),dpi=208)
