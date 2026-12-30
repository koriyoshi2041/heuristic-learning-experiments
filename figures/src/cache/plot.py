"""Rebuild cache figures locally. Python 3.10+, NumPy, Matplotlib, Poppler."""
import csv, gzip, json, os, subprocess, sys, tempfile
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
P=Path(__file__).resolve().parent
ROOT=P.parents[1]/'data'
sys.dont_write_bytecode=True
cache=tempfile.TemporaryDirectory(dir=P)
os.environ.update(MPLCONFIGDIR=cache.name, XDG_CACHE_HOME=cache.name, MPLBACKEND='Agg',SOURCE_DATE_EPOCH='0')
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
import numpy as np
font=next((n for n in ('Arial','Helvetica','Liberation Sans') if n in set(x.name for x in font_manager.fontManager.ttflist)), 'DejaVu Sans')
print('Font',font)
B,O,T,G,D='#185988','#c7522b','#087c71','#122C3D','#172f3b'
GRID='#dce4e8'
W=6.65*72
waves=('433612','904522')
mpl.rcParams.update({'font.family':font,'font.size':8.4,'font.weight':'normal','text.color':D,'axes.labelcolor':D,'xtick.color':G,'ytick.color':G,'axes.linewidth':0.5,'axes.edgecolor':G,'pdf.fonttype':42,'pdf.use14corefonts':False,'figure.facecolor':'white','savefig.facecolor':'white','lines.solid_capstyle':'round','lines.dash_capstyle':'butt','axes.unicode_minus':True})
def rows(name):
    p=ROOT/name
    with (gzip.open(p,'rt') if name.endswith('gz') else p.open()) as f:
        yield from csv.DictReader(f)
def save(name,items):
    with (P/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in items for k in r)),lineterminator='\n')
        w.writeheader();w.writerows(items)
def sheet(h):
    fig=plt.figure(figsize=(W/72,h/72),dpi=144)
    fig.H=h
    return fig
def text(f,x,y,s,size=8.5,color=D,ha='left',bold=False,**kw):
    return f.text(x/W,1-y/f.H,s,fontsize=size,color=color,weight='bold' if bold else 'normal',ha=ha,va='center',**kw)
def segment(f,x,y,x1,y1,c=G,lw=.5,ls='-',**kw):
    f.add_artist(Line2D([x/W,x1/W],[1-y/f.H,1-y1/f.H],color=c,lw=lw,ls=ls,transform=f.transFigure,**kw))
def key(f,x,y,label,c,marker=None,ls='-',lw=1.4,span=14,sz=8.4):
    segment(f,x,y,x+span,y,c,lw,ls,marker=marker,markevery=[],ms=3.4)
    if marker:
        segment(f,x+span/2,y,x+span/2,y,c,0,marker=marker,ms=3.5,mec=c,mfc='white' if c==O and ls!='-' else c)
    text(f,x+span+4,y,label,sz)
def axis(f,x,y,w,h,xlim,ylim,yticks,xticks,labels=None,yshow=True):
    a=f.add_axes([x/W,1-(y+h)/f.H,w/W,h/f.H])
    a.set(xlim=xlim,ylim=ylim)
    a.set_yticks(yticks)
    a.set_xticks(xticks,labels)
    a.spines[['right','top']].set_visible(False)
    a.tick_params(axis='both',length=2.2,pad=2.4,width=.5,labelsize=8.8)
    a.tick_params(axis='y',length=2.2 if yshow else 0,labelleft=yshow)
    a.spines['left'].set_visible(yshow)
    a.grid(axis='y',color=GRID,lw=.43)
    a.set_axisbelow(True)
    return a
def export(f,name):
    f.canvas.draw()
    bounds=f.bbox
    for obj in f.findobj(mpl.text.Text):
        if obj.get_visible() and obj.get_text() and obj.get_transform() is not None:
            box=obj.get_window_extent()
            if box.width>0 and box.height>0 and (box.x0<-.3 or box.x1>bounds.width+.3 or box.y0<-.3 or box.y1>bounds.height+.3):
                raise ValueError((name,'outside',obj.get_text(),box,bounds))
    pdf=P.parents[1]/'plates'/(name+'.pdf')
    f.savefig(pdf,format='pdf',metadata={'Title':name,'Creator':'Matplotlib'})
    plt.close(f)
    subprocess.run(['pdftoppm','-singlefile','-r','300','-png',str(pdf),str(pdf.with_suffix(""))],check=True)
    print(pdf.name,round(W/72,2),round(f.H/72,3),'in')
def signed(v):
    n=Decimal(str(v)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    return f'{n:+.2f}'.replace('-','−')
def main():
    # Reconstruct the one-trial comparison from each block and check against the archived means.
    means={(r['wave'],r['world'],r['method']):r for r in rows('B/means.csv') if r['history']=='paired' and r['k']=='1'}
    effects={(r['wave'],r['world']):r for r in rows('B/effects.csv') if (r['history'],r['k'],r['reference'],r['candidate'],r['metric'])==('paired','1','other','fixed','unseen')}
    data=[]
    for t,w in enumerate(waves,1):
        raw={(int(r['block']),r['world'],r['method']):float(r['unseen']) for r in rows(f'B/{w}.csv.gz') if r['history']=='paired' and r['k']=='1'}
        ids=np.random.default_rng(int(w)).integers(128,size=(4000,128))
        for site,world in [('I','kept'),('II','changed')]:
            costs={}
            for label,m in [('I','fixed'),('II','other'),('uniform','fresh')]:
                v=costs[label]=np.array([raw[i,world,m] for i in range(128)])
                assert abs(v.mean()-float(means[w,world,m]['unseen']))<1e-10
                data.append(dict(panel='a',run=t,wave=w,site=site,history=label,blocks=128,untried=15,misses_per_128=v.mean()))
            diff=costs['II']-costs['I']
            lo,hi=np.percentile(diff[ids].mean(1),[2.5,97.5])
            np.testing.assert_allclose([diff.mean(),lo,hi],[float(effects[w,world][k]) for k in ('saving','lo','hi')],atol=1e-10)
            data.append(dict(panel='a',run=t,wave=w,site=site,history='II minus I',blocks=128,untried=15,paired_gap=diff.mean(),lo=lo,hi=hi))
    # The stored calibration comes from two independent workload tests per seed.
    # Frozen means from the 2,048-seed calibration.
    neg,pos=-47.9384765625,32.27734375
    observed=list(rows('B/predict_blocks.csv'))
    for r in rows('B/predict.csv'):
        moved=int(r['moved']);rel=((16-2*moved)**2-16)/240
        mu=(neg+pos+(pos-neg)*.7**2*rel)/4
        v=[float(z['mean']) for z in observed if int(z['moved'])==moved]
        assert len(v)==2000
        np.testing.assert_allclose([rel,mu,np.mean(v)],[float(r[k]) for k in ('relative','predicted','observed')],atol=1e-8)
        data.append(dict(panel='b',blocks=2000,untried=15,moved=moved,relative=rel,predicted=mu,observed=float(r['observed']),lo=float(r['lo']),hi=float(r['hi']),mu_minus=neg,mu_plus=pos))
    save('cacheplot',data)
    f=sheet(157)
    text(f,2,6,'(a)  Misses per 128 requests',9.5,bold=True)
    text(f,246,6,'(b)  Misses saved per 128 requests vs. A',9.5,bold=True)
    key(f,3,21,'History I',B,'o')
    key(f,72,21,'History II',O,'s')
    key(f,143,21,'Uniform prior',G,ls=(0,(3,2)),lw=1)
    key(f,247,21,'Prediction',B,ls=(0,(3,2)),lw=1.35)
    key(f,327,21,'Simulation (95% CI)',T,'o',ls='none')
    for t,start in enumerate((17,129),1):
        a=axis(f,start,42,101,86,(-.675,1.675),(63,79),[64,68,72,76],[0,1],['I','II'],t==1)
        text(f,start+50.5,34,f'Run {t}',8.5,G,'center',True)
        for label,c,m in [('uniform',G,None),('II',O,'s'),('I',B,'o')]:
            v=[r['misses_per_128'] for r in data if r.get('run')==t and r['history']==label]
            if not m:
                a.plot([0,1],v,ls=(0,(3,2)),lw=.95,c=G)
                continue
            a.plot([0,1],v,color=c,marker=m,ms=4.2,mec='white',mew=.55,lw=1.45)
            for j,y in enumerate(v):
                a.annotate(f'{y:.2f}',(j,y),xytext=(-4.5 if j==0 else 4.5,0),textcoords='offset points',ha='right' if j==0 else 'left',va='center',color=c,fontsize=8.2,weight='bold',bbox=dict(facecolor='white',edgecolor='none',pad=.12))
    text(f,123,151,'Partition at the new site',8.6,D,'center')
    a=axis(f,264,42,210,86,(-.62,8.62),(-5.9,7.9),[-4,-2,0,2,4,6],[0,2,4,6,8])
    z=[r for r in data if r['panel']=='b']
    x=np.array([r['moved'] for r in z]);p=np.array([r['predicted'] for r in z]);v=np.array([r['observed'] for r in z])
    a.axhline(0,color=G,lw=.85)
    a.plot(x,p,ls=(0,(3,1.8)),lw=1.4,c=B)
    a.errorbar(x,v,yerr=[v-[r['lo'] for r in z],np.array([r['hi'] for r in z])-v],color=T,marker='o',ls='none',ms=2.8,capsize=3.25,elinewidth=1,capthick=.85)
    for i,y in enumerate(v):
        off=[(8,0),(4,8),(1,-10),(0,10),(-1,10)][i]
        a.annotate(signed(y),(x[i],y),xytext=off,textcoords='offset points',ha='left' if i==0 else 'center',va='center',color=T,fontsize=8.2,weight='bold',bbox=dict(facecolor='white',edgecolor='none',pad=.12))
    text(f,369,151,'Inputs moved between groups (out of 16)',8.6,D,'center')
    export(f,'cacheplot')

def adaptation():
    data=[]
    for i,w in enumerate(waves,1):
        source=[r for r in rows('B/means.csv') if r['wave']==w and r['history']=='paired' and r['method'] in ['fixed','fresh','revise']]
        assert len(source)==2*3*13
        # Scores for untried contexts and the hypothetical 16-job ledger have distinct denominators.
        for r in source:
            method=r['method']; k=int(r['k'])
            trial=float(r['paid']);work=16*float(r['all'])
            assert abs(trial+work-float(r['total16']))<1e-9
            data.append(dict(run=i,wave=w,site='I' if r['world']=='kept' else 'II',method=method,
                blocks=128,paired_trials=k,trial_executions=k*2,untried_inputs=16-k,
                misses_per_128_untried=float(r['unseen']),trial_misses=trial,work_misses_for_16_jobs=work,
                total_misses=trial+work))
    save('adaptplot',data)
    f=sheet(254)
    X=[39,178,362];span=[125,125,112]
    text(f,X[0]+span[0]/2,7,'(a)  Partition I persists',9.4,D,'center',True)
    text(f,X[1]+span[1]/2,7,'(b)  Partition shifts to II',9.4,D,'center',True)
    text(f,X[2]+span[2]/2,7,'(c)  Revisable after a shift',9.4,D,'center',True)
    key(f,28,23,'Fixed on I',O,'s',ls=(0,(3.5,2)),lw=1.3)
    key(f,100,23,'Revisable (75% on I)',B,'o')
    key(f,213,23,'Uniform prior',T,'^',ls=(0,(1.2,1.6)),lw=1.25)
    light='#aabdc6'
    key(f,350,23,'16 jobs',B,ls='-',lw=5.8,span=9)
    key(f,412,23,'Trials',light,ls='-',lw=5.8,span=9)
    text(f,8,132,'Misses per 128 requests on untried inputs',8.6,D,'center',rotation=90)
    text(f,317,132,'Total misses',8.6,D,'center',rotation=90)
    for i,y0 in enumerate([46,150],1):
        text(f,39,y0-8,f'Run {i}',8.7,G,bold=True)
        segment(f,69,y0-8,301,y0-8,GRID)
        segment(f,330,y0-8,474,y0-8,GRID)
        for j,site in enumerate(('I','II')):
            a=axis(f,X[j],y0,span[j],77,(-.35,12.35),(60,79),[60,64,68,72,76],[0,2,4,6,8,10,12],yshow=(j==0))
            for m,c,mk,style in [('fixed',O,'s',(0,(3.5,2))),('revise',B,'o','-'),('fresh',T,'^',(0,(1.2,1.6)))]:
                part=[r for r in data if r['site']==site and r['run']==i and r['method']==m]
                v=[r['misses_per_128_untried'] for r in part]
                a.plot(np.arange(13),v,c=c,ls=style,lw=1.25,marker=mk,ms=3.6 if m!='fixed' else 4.1,mec=c,
                       mew=.75,mfc='white' if m=='fixed' else c,markevery=2)
        a=axis(f,X[2],y0,span[2],77,(-1.85,13.85),(0,3450),[0,1000,2000,3000],[0,4,8,12])
        a.tick_params(axis='y',labelsize=8.75)
        part=[r for r in data if r['site']=='II' and r['run']==i and r['method']=='revise' and r['paired_trials']%4==0]
        xx=[r['paired_trials'] for r in part]
        cost=[r['trial_misses'] for r in part]
        base=[r['work_misses_for_16_jobs'] for r in part]
        a.bar(xx,base,width=2.75,color=B)
        a.bar(xx,cost,width=2.75,bottom=base,color=light)
        for x,r in zip(xx,part):
            a.annotate(f"{r['total_misses']:.0f}",(x,r['total_misses']),xytext=(0,2.5),
              textcoords='offset points',fontsize=8.6,va='bottom',ha='center',color=D)
    text(f,244,248,'Paired trials',8.6,D,'center')
    export(f,'adaptplot')

if __name__=='__main__':
    main()
    adaptation()
