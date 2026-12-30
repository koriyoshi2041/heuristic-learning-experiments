"""Redraw flight.pdf and flight.png from gate.csv, motion.csv and outcomes.csv.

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

HERE=Path(__file__).resolve().parent
INK='#162735'
BLUE='#095f82'
ORANGE='#b25014'
GREY=INK
RULE='#bcc9d0'
GRID='#dce4e8'
WIDTH=6.74*72
fonts={f.name for f in fm.fontManager.ttflist}
face=next((n for n in ('Arial','Helvetica','Liberation Sans','DejaVu Sans') if n in fonts))
mpl.rcParams.update({'font.family':face,'font.size':8.5,'axes.unicode_minus':True,
                     'pdf.fonttype':42,'ps.fonttype':42,'text.usetex':False,
                     'figure.facecolor':'white','savefig.facecolor':'white',
                     'savefig.bbox':None, 'lines.solid_capstyle':'round'})

def read(name):
    with (HERE/name).open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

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

    def dot(self,x,y,color=BLUE,d=4,marker='o',edge='white',ew=.45,z=5):
        self.ax.plot(x,y,marker=marker,ms=d,mfc=color,mec=edge,mew=ew,ls='none',zorder=z)

    def output(self,name):
        self.fig.canvas.draw()
        boxes=[]
        for t in self.ax.texts:
            bb=t.get_window_extent().transformed(self.fig.transFigure.inverted())
            assert bb.x0>=0 and bb.y0>=0 and bb.x1<=1 and bb.y1<=1, (t.get_text(),bb)
            assert t.get_fontsize()>=8.2
            for label,other in boxes:
                assert not bb.overlaps(other), (label,t.get_text())
            boxes.append((t.get_text(),bb))
        self.fig.savefig(HERE.parents[1]/"plates"/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
        self.fig.savefig(HERE.parents[1]/"plates"/(name+'.png'),dpi=300)
        print(name,face,round(self.w/72,3),round(self.h/72,3))
        plt.close(self.fig)

def gate_panel(p):
    records=read('gate.csv')
    p.label(2,7,'(a)  Gate detection',9.6,bold=True)
    p.dot(5,23,BLUE,4.6,'o',edge=BLUE,ew=.6)
    p.dot(12,23,ORANGE,4.3,'s',edge=ORANGE,ew=.6)
    p.label(19,23,'At first sight',8.4)
    p.dot(79,23,'white',4.6,'o',edge=BLUE,ew=1)
    p.dot(86,23,'white',4.3,'s',edge=ORANGE,ew=1)
    p.label(93,23,'20 ms earlier',8.4)
    p.line(159,23,170,23,GREY,.9,1,(0,(2,2)))
    p.label(175,23,'Sensor limit',8.4)
    x=scale(63,72.7,89,232)
    for cm in (64,66,68,70,72):
        p.line(x(cm),33,x(cm),105,GREY if cm==70 else GRID,.9 if cm==70 else .5,
               dash=(0,(2,2)) if cm==70 else '-')
        p.label(x(cm),114,str(cm),8.8,GREY,'center',bold=cm==70)
    p.line(89,105,232,105,RULE,.65)
    p.label(160,127,'Distance to gate (cm)',9,align='center')
    for i,(flight,key,name,c,mark) in enumerate([
        ('1','reported_cm','Reported',BLUE,'o'),
        ('1','reversed_cm','Reversed',BLUE,'o'),
        ('2','reported_cm','Reported',ORANGE,'s')]):
        before,now=[float(r[key]) for r in records if r['flight']==flight]
        assert before>now and (before>70>now)==(i!=0)
        y=44+24*i
        if i!=1: p.label(2,y,'Flight '+flight,8.8,c,bold=True)
        p.label(42,y,name,8.65,c)
        p.line(x(now),y,x(before),y,c,1.6,2)
        p.dot(x(now),y,c,5.1,mark,edge=c,ew=.4)
        p.dot(x(before),y,'white',5.1,mark,edge=c,ew=1.2)
        p.label(x(now)-5,y,f'{now:.2f}',8.65,c,'right')
        p.ax.texts[-1].set_bbox(dict(facecolor='white',edgecolor='none',pad=.3))
        p.label(x(before)+5,y,f'{before:.2f}',8.65,c)
        p.ax.texts[-1].set_bbox(dict(facecolor='white',edgecolor='none',pad=.3))
    p.line(2,80,230,80,GRID,.55)

def response_panel(p):
    p.label(249,7,'(b)  Thrust vs. change in vertical velocity (r)',9.6,bold=True)

    x=scale(0,9,275,476)
    y=scale(.65,1.02,105,21)
    for c in (0.7,0.8,0.9,1):
        p.line(x(0),y(c),x(9),y(c),GRID,.5)
        p.label(269,y(c),f'{c:.1f}',8.8,GREY,'right')
    p.line(x(0),105,x(9),105,RULE,.65)
    for lag in range(10):
        if lag in (3,7):
            p.line(x(lag),21,x(lag),105,GREY,.8,dash=(0,(2,2)))
        p.label(x(lag),114,str(lag),8.8,GREY,'center',bold=lag in (3,7))
    p.label(375,127,'Lag (20 ms frames)',9,align='center')
    motion=read('motion.csv')
    for f,c,mark,style in [('1',BLUE,'o','-'),('2',ORANGE,'s',(0,(4,2)))]:
        rows=[r for r in motion if r['flight']==f]
        assert [int(r['frame']) for r in rows]==list(range(31))
        a,v=(np.array([float(r[k]) for r in rows]) for k in ('thrust','delta_vz'))
        rho=np.array([np.corrcoef(a[9-i:31-i],v[9:31])[0,1] for i in range(10)])
        print('Flight',f,'correlations at lags 3 and 7:',rho[3],rho[7])
        assert rho.argmax()==(3 if f=='1' else 7)
        p.ax.plot(x(np.arange(10)),y(rho),color=c,ls=style,lw=1.25,zorder=3)
        for j,r in enumerate(rho):
            p.dot(x(j),y(r),c,5.1 if j in (3,7) else 3.9,mark,ew=.35)
    p.label(287,59,'Flight 1',8.9,BLUE,bold=True)
    p.label(351,83,'Flight 2',8.9,ORANGE,bold=True)

def outcome_panel(p):
    rows=read('outcomes.csv')
    assert len(rows)==4 and all((int(r['first_gates']),float(r['first_s']))==(0,2) for r in rows)
    p.label(2,146,'(c)',9.6,bold=True)
    p.label(158,146,'Selected repair',9.2,INK,'center',bold=True)
    p.label(369,146,'Next flight',9.2,INK,'center',bold=True)
    p.line(72,153,240,153,RULE,.7)
    p.line(250,153,482,153,RULE,.7)
    p.label(3,162,'First flight',8.5,bold=True)
    for xx,label in [(111,'Score'),(196,'Two signals'),(309,'Offset reversal'),(425,'Delay correction')]:
        p.label(xx,162,label,8.5,INK,'center',bold=True)
    p.line(2,170,482,170,RULE,.65)
    names={'T':'Delay','G':'Gate offset'}
    for i,c,mark in [('1',BLUE,'o'),('2',ORANGE,'s')]:
        curr={r['repair']:r for r in rows if r['flight']==i}
        y=180+17*(int(i)-1)
        p.dot(7,y,c,5.1,mark)
        p.label(15,y,'Flight '+i,8.55,c,bold=True)
        for xx,key in [(111,'score'),(196,'cues')]:
            choice=curr['G'][key]
            assert curr['T'][key]==choice
            p.label(xx,y,names[choice],8.5,INK,'center')
        for xx,key in [(309,'G'),(425,'T')]:
            r=curr[key]
            win=int(r['next_gates'])==5
            assert win==(r['cues']==key)
            seconds=float(r['finish_s'] if win else r['rollout_s'])
            label=('Finished' if win else 'Stopped')+f'  {seconds:.2f} s'
            p.label(xx,y,label,8.55,c if win else GREY,'center',bold=win)
    p.line(2,189,482,189,GRID,.5)
    p.line(2,206,482,206,RULE,.65)

if __name__=='__main__':
    c=Canvas(WIDTH,209)
    gate_panel(c)
    response_panel(c)
    outcome_panel(c)
    c.output('flight')
