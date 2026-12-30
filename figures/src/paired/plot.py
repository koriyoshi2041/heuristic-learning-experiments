"""Print-scale vector plates and high-resolution review images from the local CSVs."""
from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, Polygon

here=Path(__file__).resolve().parent
out=here.parents[1]/'plates'
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
                     'pdf.fonttype':42,'savefig.facecolor':'white','axes.unicode_minus':True})
ink='#122C3D'
muted=ink
light='#CFDDE2'
teal='#007B70'
blue='#0F628B'
orange='#BC4C1A'
faint='#E2F3EF'
white='#FFFFFF'
W=480
def read(file):
    with (here/(file+'.csv')).open() as f:
        return list(csv.DictReader(f))

def start(h):
    global fig,ax
    fig=plt.figure(figsize=(W/72,h/72),dpi=144)
    ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(h,0))
    ax.set_axis_off()

def text(x,y,s,size=9.25,col=ink,ha='left',bold=False):
    ax.text(x,y,s,fontsize=size,color=col,ha=ha,va='center',weight='bold' if bold else 'normal',zorder=6)
def head(x,t):
    text(x,7,t,10.25,ink,'left',True)
def seg(x,y,a,b,c=light,w=.65,style='-',z=1):
    ax.plot([x,a],[y,b],lw=w,ls=style,c=c,solid_capstyle='round',zorder=z)
def rect(x,y,w,h,color):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=color,edgecolor='none',zorder=0))
def mark(x,y,c,kind='o',s=4.8,fill=True,ec=None):
    ax.plot(x,y,marker=kind,ms=s,mec=c if ec is None else ec,mfc=c if fill else white,
            mew=.95,ls='none',zorder=4)
def save(name):
    fig.canvas.draw()
    box=fig.bbox
    for obj in ax.texts:
        extent=obj.get_window_extent()
        assert extent.x0>=box.x0-1 and extent.x1<=box.x1+1 and extent.y0>=box.y0-1 and extent.y1<=box.y1+1, obj
    fig.savefig(out/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(out/(name+'.png'),dpi=288)
    plt.close(fig)

def history():
    # Site pair and decisions use the same sixteen columns. Each number indexes
    # one four-bit input, with p the least significant bit.
    rows=read('history')
    start(152)
    xs=[104+i*23.7 for i in range(16)]
    text(2,8,'Input',9.3,bold=True)
    for i,x in enumerate(xs):
        text(x,8,str(i),9.2,ink,'center',i==0)
    for y in [17,90]:
        seg(1,y,474,y,ink,.65)
    seg(50,53.5,474,53.5,light)
    seg(50,111,474,111,light)
    text(2,35,'Site 1',9.3,ink,'left',True)
    text(2,72,'Site 2',9.3,ink,'left',True)
    text(2,101,'Before',9.3,ink,'left',True)
    text(2,131,'After',9.3,ink,'left',True)
    for row,x in zip(rows,xs):
        if row['I1']!=row['II1']:
            rect(x-10,20,20,31,'#FCE7B8')
            rect(x-10,56,20,31,'#FCE7B8')
        if row['after_I']!=row['after_II']:
            rect(x-10,114,20,34,'#BDE7E0')
        if row['tested']=='1':
            for y in [122,140]:
                mark(x,y,orange,s=15,fill=False)
    for y,lbl,k in [(28,'I','I1'),(43,'II','II1'),(64,'I','I2'),(79,'II','II2'),
                    (101,'I, II','before'),(122,'I','after_I'),(140,'II','after_II')]:
        text(67,y,lbl,9.3,ink,'center',True)
        for x,r in zip(xs,rows):
            letter=r[k]
            text(x,y,letter,9.5,blue if letter=='B' else ink,'center',letter=='B')
    save('thread')

def second():
    start(127)
    beliefs={r['observed']:r for r in read('belief')}
    head(1,'(a)  Probability of B winning at Z')
    head(247,'(b)  Misses saved per 128 requests')
    X=[40,98,160]
    Y=lambda p:61-(p-.5)*186
    for x,label in zip(X,['None','X','X, Y']):
        text(x,108,label,9.2,ink,'center')
    text(98,121,'Observed wins for A',9.25,ink,'center')
    for case in ['','X=A','Y=A']:
        assert float(beliefs[case]['plus_Z'])==float(beliefs[case]['minus_Z'])==.5
    for g in [.3,.4,.5,.6,.7]:
        y=Y(g)
        seg(30,y,168,y,ink if g==.6 else light,.78 if g==.6 else .55,(0,(3,2)) if g==.6 else '-')
        text(25,y,f'{g:.0%}',9.1,ink,'right',g==.6)
    seg(X[0],Y(.5),X[1],Y(.5),ink,1.75)
    for key,col,shape,archive in [('plus',blue,'o','I'),('minus',orange,'s','II')]:
        row=beliefs['X=A Y=A']
        p=float(row[key+'_Z'])
        end=Y(p)
        seg(X[1],Y(.5),X[2],end,col,1.75,'-' if key=='plus' else (0,(3,2)))
        mark(X[2],end,col,shape,5.5)
        text(172,end,f'{archive}   {p:.2%}',9.6,col,'left',True)
    for x in X[:2]:
        mark(x,61,ink,s=5.6)
    scale=lambda x:431+x*8.1
    for i in [-12,-8,-4,0,4]:
        x=scale(i)
        seg(x,21,x,99,ink if i==0 else light,.84 if i==0 else .55)
        text(x,108,str(i).replace('-','−'),9.1,ink,'center')
    for j,(name,lbl) in enumerate([('matching','Matched'),('opposite','Reversed')]):
        top=33+42*j
        text(248,top+8,lbl,9.25,ink,'left',True)
        for k in [0,1]:
            row,=[r for r in read('savings') if r['method']==name and int(r['wave'])==k+1]
            v,lo,hi=[float(row[key]) for key in ('saved_vs_pairs','lo','hi')]
            y=top+16*k
            text(298,y,'Run '+str(k+1),9)
            x=scale(v)
            seg(scale(lo),y,scale(hi),y,ink,1.25)
            for b in [lo,hi]:seg(scale(b),y-2.6,scale(b),y+2.6,ink,.9)
            mark(x,y,ink,'o' if not k else 's',5,not k)
            text((x+10 if j else 425),y,f'{v:+.2f}'.replace('-','−'),9.25,ink,'left' if j else 'right',True)
    save('secondlesson')

def delay():
    start(117)
    trace=read('trace')
    share=read('returns')
    head(1,'(a)  Display number')
    head(273,'(b)  Disagreement at next check')
    for x,t in [(23,'840'),(135,'841–863'),(244,'864')]:
        text(x,29,t,9.2,ink,'center')
    for x,t in [(23,'X'),(135,'Favorite')]:
        text(x,43,t,9.2,ink,'center',True)
    for j,world in enumerate(['hidden','stable']):
        obs=[r for r in trace if r['world']==world]
        y=62+j*20
        mark(23,y,teal,s=7.1,fill=not j)
        for i,r in enumerate(obs[1:24]):
            x=47+8*i
            mark(x,y,ink,s=4.5,fill=r['click']=='1')
        text(244,y,obs[-1]['option'],11.5,teal if not j else ink,'center',True)
    for x,t,f in [(83,'Click',True),(139,'No click',False)]:
        mark(x,104,ink,s=5.4,fill=f)
        text(x+8,104,t,9.2)
    x=lambda v:341+v*125
    for t in [0,.5,1]:
        seg(x(t),31,x(t),87,light)
        text(x(t),100,f'{t:.0%}',9.1,ink,'center')
    for y,r,title,m in zip([45,74],share,['Guided','Random'],['o','s']):
        different=int(r['click_only'])+int(r['miss_only'])
        n=int(r['n'])
        assert int(r['miss_only'])==0
        a=x(different/n)
        text(274,y,title,9.4,ink,'left',True)
        seg(x(0),y,a,y,teal,2)
        mark(a,y,teal if m=='o' else ink,m,6.1)
        text(a+8,y,f'{different}/{n}',9.5,ink,'left',True)
    save('nextcheck')

def repair():
    start(143)
    rows=read('shots')
    data={key:np.array([int(r[key]) for r in rows]) for key in rows[0] if key!='table'}
    head(1,'(a)  Correct stroke choices')
    head(240,'(b)  Extra hits over the fixed rule')
    scale=lambda p:79+p*140
    for v in [0,.25,.5,.75,1.]:
        x=scale(v)
        seg(x,47,x,111,light,.55)
        text(x,124,f'{v:.0%}',9.05,ink,'center')
    for x,c,m,t in [(39,blue,'o','Fixed'),(120,teal,'s','Calibrated')]:
        mark(x,28,c,m,5.25,m=='s')
        text(x+8,28,t,9.15)
    for i,(stem,title) in enumerate([('old','Old only'),('new','New only')]):
        y=62+i*37
        n=sum(data[stem+'_only'])
        text(2,y-5,title,9.2,ink,'left',True)
        text(2,y+7,f'n = {n}',9.1)
        xx=[scale(sum(data[m+'_'+stem])/n) for m in ('fixed','guard')]
        seg(xx[0],y,xx[1],y,ink,1.35)
        for x,m,c,k in zip(xx,['fixed','guard'],[blue,teal],['o','s']):
            mark(x,y,c,k,5.75,k=='s')
            text(x+(6 if k=='s' else -6),y-10 if k=='s' else y+10,
                 str(sum(data[m+'_'+stem])),9.2,c,'center',True)
    before=data['guard96']-data['fixed96']
    after=data['guard88']-data['fixed96']
    assert np.all(before>=after)
    assert [r['table'][0] for r in rows]==list('LHMD')*6
    for label,a in [('96 jobs',before),('88 jobs',after)]:
        rng=np.random.default_rng(177021)
        means=np.mean([rng.choice(v,size=(20000,6)).mean(1) for v in a.reshape(6,4).T],axis=0)
        print(label,a.mean(),np.quantile(means,[.025,.975]))
    y=lambda v:97-1.85*v
    x=lambda i:267+8.9*i
    for t in [-8,0,10,20,30]:
        seg(261,y(t),476,y(t),ink if t==0 else light,.9 if t==0 else .55)
        text(257,y(t),str(t).replace('-','−'),9.0,ink,'right')
    for i,j in enumerate(sorted(range(len(rows)),key=lambda k:(after[k],before[k]))):
        seg(x(i),y(before[j]),x(i),y(after[j]),ink,1)
        same=before[j]==after[j]
        mark(x(i),y(before[j]),blue,'o',7.6 if same else 4.8,False)
        mark(x(i),y(after[j]),teal,'s',3 if same else 4)
    for a,s,c,m,f in [(280,'96 jobs',blue,'o',False),(359,'8 tests + 88 jobs',teal,'s',True)]:
        mark(a,28,c,m,5.2,f)
        text(a+8,28,s,9.15)
    text(367,132,'Table (ranked by net gain)',9.25,ink,'center')
    save('recoveries')

if __name__=='__main__':
    history()
    second()
    delay()
    repair()
