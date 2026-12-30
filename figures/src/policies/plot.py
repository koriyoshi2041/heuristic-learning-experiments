"""Compare revisions after a single trial with the measured cost after four."""
import csv
from pathlib import Path
import matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
D=Path(__file__).resolve().parent
E=D.parents[1]/'data'
P=D.parent
def read(f):
    with f.open() as s:
        return list(csv.DictReader(s))
def save(f,name,keys,rows):
    with (D/(name+'.csv')).open('w',newline='') as s:
        w=csv.writer(s,lineterminator='\n')
        w.writerow(keys)
        w.writerows(rows)
    f.savefig(D.parents[1]/'plates'/(name+'.pdf'),metadata={'CreationDate':None,'Creator':'Matplotlib'})
    f.savefig(D.parents[1]/'plates'/(name+'.png'),dpi=288)
    plt.close(f)
ink='#1b3346'
blue='#185988'
orange='#AC401B'
grey=ink
teal='#087c71'
grid='#ccd9de'
mpl.rcParams.update({'font.family':'sans-serif','font.size':8.9,'font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],'pdf.fonttype':42,'axes.linewidth':.55,'axes.edgecolor':grey,'text.color':ink,'axes.labelcolor':ink,'xtick.color':grey,'ytick.color':grey,'xtick.major.size':2.3,'xtick.major.width':.6,'xtick.major.pad':2})
def axes(ax):
    for s in ('top','left','right'): ax.spines[s].set_visible(False)
    ax.grid(axis='x',lw=.45,color=grid,zorder=0)
    ax.set_yticks([])
    ax.set_axisbelow(True)
    ax.axvline(0,color=grey,lw=.85,zorder=1)

def first():
    fs=read(E/'A/first.csv')
    cs=read(E/'A/comparisons.csv')
    fig=plt.figure(figsize=(6.65,1.86))
    tab=fig.add_axes([.01,.162,.42,.612],xlim=(-2.2,2),ylim=(-.46,2.54))
    ax=fig.add_axes([.49,.162,.49,.612],xlim=(-6.45,10.15),ylim=(-.46,2.54))
    tab.axis('off')
    axes(ax)
    ax.set_xticks([-6,-4,-2,0,2,4,6,8,10])
    fig.text(.012,.918,'(a)  Changed choices (out of 15)',weight='bold',fontsize=9.8)
    fig.text(.465,.918,'(b)  Misses saved per 128 requests',weight='bold',fontsize=9.8)
    for j,v in enumerate('AB'):
        tab.text(j+.5,2.63,v+' wins',ha='center',va='bottom',weight='bold',color=grey,fontsize=8.8)
    output=[]
    for row,(model,alias) in enumerate(zip(['point_focus','project','sign'],['Exact lookup','Lookup by flag','Vote on direction'])):
        y=2-row
        tab.text(-2.17,y,alias,ha='left',va='center')
        vals=[]
        for j,v in enumerate('AB'):
            counts={float(t['mean_B_on_other_15']) for t in fs if t['task']==model and t['winner']==v}
            assert len(counts)==1
            z=counts.pop()
            vals.append(int(z))
            tab.add_patch(Rectangle((j+.04,y-.42),.92,.84,facecolor=['#ecf0f3','#85b5b4','#357d7d'][0 if not z else int(z)-6],lw=0))
            tab.text(j+.5,y,str(int(z)),ha='center',va='center',fontsize=9.5,color='white' if z==8 else ink,weight='bold')
        for name,c,marker,off,label in [('both',blue,'o',.171,'Same flag'),('moved',orange,'D',-.171,'Different flag')]:
            r,=[t for t in cs if t['task']==model and t['arm']=='F' and t['against']=='stay' and t['arm2']=='N' and t['metric']=='gain' and t['site']==name]
            x,lo,hi=(float(r[k]) for k in ['delta','lo','hi'])
            output.append([alias,*vals,name,x,lo,hi])
            ax.errorbar(x,y+off,xerr=[[x-lo],[hi-x]],fmt=marker,color=c,lw=1.24,ms=4.7 if marker=='o' else 4,capsize=2,zorder=3,label=label if row==0 else None)
            ax.text((lo-.27 if x>5 else hi+.32),y+off,('%+.2f'%x if x else '0').replace('-','−'),va='center',ha='right' if x>5 else 'left',fontsize=8.8,color=c)
    ax.legend(ncol=2,loc='lower center',frameon=False,bbox_to_anchor=(.5,1.01),fontsize=8.75,handlelength=1,handletextpad=.45,columnspacing=1.2,borderpad=0,borderaxespad=.2)
    save(fig,'reach',['rule','A_win','B_win','site','gain','lo','hi'],output)

def pen():
    """Reconstruct the gated outcome from matched branches. Units are release seeds."""
    from math import sqrt
    root=E/'I'
    traj=read(root/'paired.csv')
    mech=read(root/'mechanism.csv')
    data={(r['env'],r['policy'],int(r['seed'])):r for r in traj}
    seeds=sorted({k[2] for k in data})
    assert len(data)==len(traj)==768 and len(seeds)==128
    output=[]
    fig=plt.figure(figsize=(6.65,2.10))
    ax=fig.add_axes([.153,.224,.357,.538])
    fig.text(.008,.914,'(a)  Successful runs at 60 s',weight='bold',fontsize=9.8)
    fig.text(.573,.914,'(b)  Contact friction (n = 16)',weight='bold',fontsize=9.8)
    ax.set(xlim=(-3,103),ylim=(-.50,3.50),xticks=np.arange(0,101,25),xticklabels=['0','32','64','96','128'])
    ax.set_yticks([3,2,1,0],['Original','Slower','Revised','Selector'])
    ax.tick_params(axis='y',length=0,pad=4)
    ax.spines[['left','top','right']].set_visible(False)
    ax.grid(axis='x',color=grid,lw=.55)
    ax.set_axisbelow(True)
    ax.set_xlabel('Runs (out of 128)',labelpad=2)
    for i,role in enumerate(['original','slow','repair','selector']):
        for env,marker,offset,clr,tag in [('base','o',.158,blue,'Original friction'),('slide','s',-.158,orange,'Doubled')]:
            successes=0
            for seed in seeds:
                paths=[data[env,key,seed] for key in ['original','slow','repair']]
                assert len({r['joint_hash'] for r in paths})==1 and all(not r['prefix_touch_ms'] for r in paths)
                pick=paths[0]['selected'] if role=='selector' else role
                successes+=int(data[env,pick,seed]['full'])
            n=len(seeds);p=successes/n;z=1.95996398454
            den=1+z*z/n;centre=(p+z*z/(2*n))/den
            spread=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
            lo=max(0,centre-spread);hi=min(1,centre+spread)
            y=3-i+offset
            ax.errorbar(100*p,y,xerr=[[100*(p-lo)],[100*(hi-p)]],fmt=marker,color=clr,lw=1.15,ms=4,capsize=1.7,label=tag if i==0 else None)
            ax.text(100*(hi+.047 if p<.65 else lo-.047),y,str(successes),ha='left' if p<.65 else 'right',va='center',fontsize=8,color=clr)
            output.append(['test',env,role,'full',n,successes,lo,hi])
    ax.legend(loc='lower center',bbox_to_anchor=(.43,1.007),frameon=False,fontsize=8.7,ncol=2,handlelength=1.1,handletextpad=.35,columnspacing=1.1,borderpad=0,borderaxespad=.4)
    cols=[.747,.905]
    for x,txt in zip(cols,['Switched','Sustained\nrotation']):
        fig.text(x,.736,txt,ha='center',va='center',weight='bold',fontsize=8.7)
    fig.text(.572,.731,'Doubled\nfriction',ha='left',va='center',fontsize=8.7)
    for i,(px,hx,lab) in enumerate([('1','1','Neither'),('2','1','Pen only'),('1','2','Fingers'),('2','2','Both')]):
        r=[t for t in mech if t['policy']=='original' and t['hand_x']==hx and t['pen_x']==px]
        assert len(r)==16
        y=.602-.13*i
        fig.text(.572,y,lab,va='center',fontsize=8.75)
        for j,(metric,val,c) in enumerate([('switch',sum(t['selected']=='repair' for t in r),teal),('turning',sum(int(t['still_turning']) for t in r),blue)]):
            fig.add_artist(Rectangle((cols[j]-.069,y-.057),.138,.114,transform=fig.transFigure,facecolor=c,alpha=.08+.87*val/16,edgecolor='none'))
            fig.text(cols[j],y,str(val),va='center',ha='center',color='white' if val>=10 else ink,fontsize=8.45,weight='bold')
            output.append(['development',lab,'selector' if j==0 else 'original',metric,16,val,'',''])

    save(fig,'penplot',['panel','setting','policy','metric','n','count','wilson_low','wilson_high'],output)

if __name__=='__main__':
    first()
    pen()
