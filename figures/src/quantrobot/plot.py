"""Redraw the paper figures from the four compact plotting CSVs.

Run with python -B plot.py. Axes are placed in physical points (72 per inch).
Requires NumPy, Matplotlib, and Arial or the metric-compatible Liberation Sans.
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

HERE=Path(__file__).resolve().parent
INK='#162735'
BLUE='#185988'
ORANGE='#c7522b'
TEAL='#087c71'
GREY=INK
RULE='#bcc9d0'
GRID='#dce4e8'
WIDTH=6.65*72
fonts={f.name for f in fm.fontManager.ttflist}
face=next((n for n in ('Arial','Helvetica','Liberation Sans','DejaVu Sans') if n in fonts))
mpl.rcParams.update({'font.family':face,'font.size':8.5,'axes.unicode_minus':True,
                     'pdf.fonttype':42,'ps.fonttype':42,'text.usetex':False,
                     'figure.facecolor':'white','savefig.facecolor':'white',
                     'savefig.bbox':None, 'lines.solid_capstyle':'round'})

def read(name):
    with (HERE/name).open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

def pretty(v,sign=False):
    return (f'{float(v):+.2f}' if sign else f'{float(v):.2f}').replace('-','−')

def tick(v):
    return f'{v:g}'.replace('-','−')

def scale(lo,hi,left,right):
    return lambda v:left+(v-lo)*(right-left)/(hi-lo)

class Canvas:
    def __init__(self,width,height):
        self.w=width
        self.h=height
        self.fig=plt.figure(figsize=(width/72,height/72),dpi=144)
        self.ax=self.fig.add_axes([0,0,1,1],xlim=(0,width),ylim=(height,0))
        self.ax.axis('off')

    def label(self,x,y,text,size=8.5,color=INK,align='left',bold=False,angle=0):
        self.ax.text(x,y,text,fontsize=size,color=color,ha=align,va='center',
                     weight='bold' if bold else 'normal',rotation=angle,zorder=7)

    def line(self,x,y,xx,yy,color=GRID,w=.5,z=1,dash='-'):
        self.ax.plot([x,xx],[y,yy],color=color,lw=w,zorder=z,ls=dash)

    def field(self,x,y,w,h,color):
        self.ax.add_patch(Rectangle((x,y),w,h,fc=color,ec='none',zorder=0))

    def dot(self,x,y,color=BLUE,d=4,marker='o',edge='white',ew=.45,z=5):
        self.ax.plot(x,y,marker=marker,ms=d,mfc=color,mec=edge,mew=ew,ls='none',zorder=z)

    def interval(self,sc,y,r,c,marker='o',d=4.4,lw=1.3):
        a,m,b=[sc(float(r[k])) for k in ['lo','mean','hi']]
        self.line(a,y,b,y,c,lw,3)
        for x in [a,b]: self.line(x,y-2,x,y+2,c,.85,3)
        self.dot(m,y,c,d,marker)

    def output(self,name):
        self.fig.canvas.draw()
        for t in self.ax.texts:
            bb=t.get_window_extent().transformed(self.fig.transFigure.inverted())
            assert bb.x0>=0 and bb.y0>=0 and bb.x1<=1 and bb.y1<=1, (t.get_text(),bb)
        self.fig.savefig(HERE.parents[1]/'plates'/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
        self.fig.savefig(HERE.parents[1]/'plates'/(name+'.png'),dpi=360)
        print(name,face,round(self.w/72,3),round(self.h/72,3))
        plt.close(self.fig)

def pushplot():
    raw=read('push_stations.csv')
    stats={r['metric']:r for r in read('push_summary.csv')}
    r=stats['gain_matched']
    g=np.sort([float(v['gain_matched']) for v in raw])
    assert len(g)==32 and min(g)>0 and max(g)<4.15
    p=Canvas(WIDTH,165)
    p.label(2,7,'(a)  Gains at 32 workstations',10,bold=True)
    x=scale(1,32,31,176)
    y=scale(0,4.25,136,21)
    p.field(27,y(float(r['hi'])),153,y(float(r['lo']))-y(float(r['hi'])),'#dcebf4')
    for n in range(5):
        p.line(27,y(n),180,y(n),GREY if n==0 else GRID,.85 if n==0 else .5)
        p.label(21,y(n),str(n),8.3,GREY,'right')
    p.label(6,78,'Gain over reassignment (steps)',8.6,INK,'center',angle=90)
    p.line(27,y(float(r['mean'])),180,y(float(r['mean'])),BLUE,1.05,2,(0,(3,2)))
    for i,v in enumerate(g,1):
        p.dot(x(i),y(v),BLUE,4.45)
    for i in (1,8,16,24,32):
        p.line(x(i),136,x(i),138.5,GREY,.6)
        p.label(x(i),145,str(i),8.2,GREY,'center')
    p.label(103,158,'Workstations ranked by gain',8.6,INK,'center')
    p.label(31,34,'Mean  '+pretty(r['mean'],True)+' steps',9.4,BLUE,bold=True)
    p.label(31,47,'95% CI  ['+pretty(r['lo'])+', '+pretty(r['hi'])+']',8.4,INK)
    p.label(198,7,'(b)  Steps on target per job',10,bold=True)
    p.label(198,24,'Policy',8.6,bold=True)
    p.label(295,24,'First 8',8.4,align='right',bold=True)
    p.label(335,24,'Next 16',8.4,align='right',bold=True)
    p.label(414,24,'All 24 jobs',8.6,align='center',bold=True)
    p.line(198,32,476,32,RULE,.7)
    sc=scale(19.4,27.0,350,444)
    for t in (20,22,24,26):
        p.line(sc(t),32,sc(t),138,GRID,.5)
        p.label(sc(t),145,tick(t),8.2,GREY,'center')
    p.line(350,138,444,138,GREY,.65)
    methods=[('restricted','Fixed groups',GREY,'o'),('matched','Reassigned',GREY,'o'),
             ('regroup','Regrouped',BLUE,'o'),('smooth','Smoothed',GREY,'o'),
             ('fixedB','Fixed B',GREY,'s'),('fixedC','Fixed C',ORANGE,'s'),
             ('smoothC','C then adapt',TEAL,'D')]
    for i,(k,label,c,marker) in enumerate(methods):
        yy=40+14.9*i
        style=c if c!=GREY else INK
        p.label(198,yy,label,8.55,style,bold=c!=GREY)
        for xx,suffix in [(295,'_first8'),(335,'_next16')]:
            p.label(xx,yy,pretty(stats[k+suffix]['mean']),8.6,INK,'right')
        rr=stats[k+'24']
        p.interval(sc,yy,rr,c,marker,d=4.9)
        p.label(475,yy,pretty(rr['mean']),8.6,style,'right',bold=c!=GREY)
    p.line(198,92,476,92,RULE,.5)
    p.label(397,158,'Mean and 95% CI',8.45,INK,'center')
    p.output('pushplot')

def swarm(xs,space=5.4,square=False):
    # Move points only vertically, in display units. Preserve every effect value.
    placed=[]
    for x in sorted(xs):
        near=[(px,py) for px,py in placed if abs(px-x)<space]
        options=[0.]
        for px,py in near:
            jump=space if square else np.sqrt(max(0,space**2-(px-x)**2))
            options.extend([py-jump,py+jump])
        for y in sorted(options,key=abs):
            if all((abs(py-y)>=space-1e-7 if square else (px-x)**2+(py-y)**2>=space**2-1e-7) for px,py in near):
                placed.append((x,y))
                break
    assert len(xs)==len(placed)
    lo,hi=min(v for _,v in placed),max(v for _,v in placed)
    return [(k,v-(lo+hi)/2) for k,v in placed]

def slideplot():
    summary={r['metric']:r for r in read('slide_summary.csv') if r['h']=='48'}
    t=[r for r in read('slide_tables.csv') if r['h']=='48']
    p=Canvas(WIDTH,146)
    layers=[('F','Friction only'),('L','Friction + lag'),('N','Near default')]
    for i,(_,title) in enumerate(layers):
        p.label(56,30+i*23,title,8.6,INK,'right')
    p.label(56,102,'All 36',8.65,INK,'right',True)
    for i,(key,title,c,mark) in enumerate([
            ('fixed_vs_work','(a)  Fixed test − next job',BLUE,'o'),
            ('adaptive_vs_fixed','(b)  Adaptive test − fixed test',ORANGE,'s')]):
        l=65+i*214
        right=l+195
        p.label(l,7,title,10,INK,bold=True)
        x=scale(-3.65,5.45,l,right)
        for n in [-3,-2,-1,0,1,2,3,4,5]:
            p.line(x(n),19,x(n),113,GREY if not n else GRID,.95 if not n else .45)
            p.line(x(n),113,x(n),115,GREY,.55)
            p.label(x(n),122,tick(n),8.3,GREY,'center')
        p.line(l,113,right,113,GREY,.65)
        for j,(g,_) in enumerate(layers):
            y=30+23*j
            values=[float(v['paired_gain']) for v in t if v['metric']==key and v['stratum']==g]
            assert len(values)==12 and min(values)>-3.45 and max(values)<5.25
            for xp,yp in swarm([x(v) for v in values],5.65 if i==0 else 5.05,square=i==1):
                assert abs(yp)<10.5
                p.dot(xp,y+yp,c,5.05 if not i else 4.55,mark,ew=.45)
        r=summary[key]
        p.line(l,89,right,89,RULE,.65)
        p.interval(x,102,r,INK,'D',d=6.6,lw=1.65)
        info=pretty(r['mean'],True)+'  ['+pretty(r['lo'])+', '+pretty(r['hi'])+']'
        p.label(x(float(r['hi']))+6,102,info,8.3,INK,bold=True)
    p.label(264,138,'Difference in expected successes over 50 shots',9,INK,'center')
    p.output('slideplot')


def pushdetail():
    st=read('push_stations.csv')
    agg={t['metric']:t for t in read('push_summary.csv')}
    a='adaptC_gain24'
    b='adaptC_end_pp24'
    data=np.array([(float(t[a]),float(t[b])) for t in st])
    neg=int((data[:,0]<0).sum())
    pos=int((data[:,0]>0).sum())
    assert neg+pos==len(data)==32 and np.all(data[:,1]<0)
    assert np.all((data[:,0]>-.58)&(data[:,0]<.86)&(data[:,1]>-3.77))
    p=Canvas(3.23*72,158)
    x=scale(-.60,.85,30,228)
    y=scale(-3.8,.13,130,18)
    p.label(30,7,'C then adapt − fixed C',9.7,INK,bold=True)
    for n in np.arange(-.6,.81,.2):
        n=round(float(n),1)
        if abs(n)<.001:n=0
        p.line(x(n),y(0),x(n),130,GREY if not n else GRID,.9 if not n else .45)
        p.label(x(n),138,tick(n),8.2,GREY,'center')
    p.line(30,130,228,130,GREY,.55)
    for n in (0,-1,-2,-3):
        p.line(30,y(n),228,y(n),GREY if not n else GRID,.9 if not n else .45)
        p.label(24,y(n),tick(n),8.3,GREY,'right')
    p.label(6,76,'Change in final success (pp)',8.7,INK,'center',angle=90)
    p.label(129,151,'Change in steps on target per job',8.6,INK,'center')
    # Preserve both coordinates. When centers fall within a point of one
    # another, show the second marker inside the first at its true position.
    drawn=[]
    for dx,dy in data:
        near=any(np.hypot(x(dx)-px,y(dy)-py)<1 for px,py in drawn)
        drawn.append((x(dx),y(dy)))
        if dx<0:
            p.dot(x(dx),y(dy),ORANGE,4.5,'s',edge='white',ew=.35)
        elif near:
            p.dot(x(dx),y(dy),TEAL,1.85,'o',edge=TEAL,ew=0)
        else:
            p.dot(x(dx),y(dy),'white',4.25,'o',edge=TEAL,ew=.83)
    xm=x(float(agg[a]['mean']))
    ym=y(float(agg[b]['mean']))
    low,high=[y(float(agg[b][q])) for q in ('lo','hi')]
    p.line(xm,low,xm,high,INK,1.15,6)
    for j in (low,high):p.line(xm-1.9,j,xm+1.9,j,INK,.85,6)
    xlo,xhi=[x(float(agg[a][q])) for q in ('lo','hi')]
    p.line(xlo,ym,xhi,ym,INK,1.15,6)
    for j in (xlo,xhi):p.line(j,ym-1.9,j,ym+1.9,INK,.85,6)
    p.dot(xm,ym,INK,5.7,'D',ew=.5,z=7)
    p.dot(157,92,'white',4.4,'o',edge=TEAL,ew=.95)
    p.label(164,92,f'More steps ({pos})',8.3)
    p.dot(157,104,ORANGE,4.5,'s')
    p.label(164,104,f'Fewer steps ({neg})',8.3)
    p.dot(157,116,INK,5.7,'D')
    p.label(164,116,'Mean, 95% CIs',8.3)
    p.output('pushdetail')

if __name__=='__main__':
    pushplot()
    slideplot()
    pushdetail()
