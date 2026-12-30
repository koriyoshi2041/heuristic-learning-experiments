"""Rebuild endpoint.pdf and endpoint.png from endpoint.csv.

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
ORANGE='#AD401B'
TEAL='#00675D'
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

    def label(self,x,y,text,size=9,color=INK,align='left',bold=False,angle=0):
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
        boxes=[]
        for t in self.ax.texts:
            bb=t.get_window_extent().transformed(self.fig.transFigure.inverted())
            assert bb.x0>=0 and bb.y0>=0 and bb.x1<=1 and bb.y1<=1, (t.get_text(),bb)
            for label,other in boxes:
                assert not bb.overlaps(other), (label,t.get_text())
            boxes.append((t.get_text(),bb))
        self.fig.savefig(HERE.parents[1]/'plates'/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
        self.fig.savefig(HERE.parents[1]/'plates'/(name+'.png'),dpi=360)
        print(name,face,round(self.w/72,3),round(self.h/72,3))
        plt.close(self.fig)

def draw():
    rows=read('endpoint.csv')
    tables=[r for r in rows if r['kind']=='table']
    m={r['method']:r for r in rows if r['kind']=='method'}
    assert [r['table'] for r in tables]==[s+f'{i:02d}' for s in 'LHMD' for i in range(1,5)]
    missed=sum(r['single_success']==r['tap_hit_success']=='0' for r in tables)
    assert missed==15 and all(int(r['slots'])==1536 for r in m.values())
    p=Canvas(WIDTH,168)
    p.label(2,7,'(a)  Trial error (cm)',10.4,bold=True)
    p.dot(103,7,TEAL,5)
    p.label(109,7,'Direct',9)
    p.dot(142,7,BLUE,5,'s')
    p.label(148,7,'Tap + hit',9)
    x0,x1=18,191
    def x(i): return x0+((i//4)*4.6+i%4+.5)*(x1-x0)/17.8
    y=scale(0,18,71,18)
    g=scale(-4,10,137,92)
    p.field(x0,y(5),x1-x0,y(0)-y(5),'#e5f4ef')
    for k in (0,5,10,15):
        p.line(x0,y(k),x1,y(k),TEAL if k==5 else GRID,.65 if k==5 else .5,
               dash=(0,(2,2)) if k==5 else '-')
        p.label(13,y(k),str(k),9,TEAL if k==5 else GREY,'right')
    p.label(2,82,'Gain over fixed angle (jobs)',9.5,bold=True)
    for k in (-3,0,3,6,9):
        p.line(x0,g(k),x1,g(k),GREY if k==0 else GRID,.8 if k==0 else .5)
        p.label(13,g(k),tick(k),9,GREY,'right')
    for i in (4,8,12):
        b=(x(i)+x(i-1))/2
        p.line(b,18,b,y(5),GRID)
        p.line(b,92,b,137,GRID)
    for i,r in enumerate(tables):
        u,v=float(r['single_cm']),float(r['tap_hit_cm'])
        p.line(x(i)-2.05,y(u),x(i)+2.05,y(v),RULE,.85)
        p.dot(x(i)-2.05,y(u),TEAL,4.1,edge='white',ew=.3)
        p.dot(x(i)+2.05,y(v),BLUE,3.8,'s',ew=.3)
        val=int(r['gain_vs_fixed'])
        p.ax.add_patch(Rectangle((x(i)-2.8,min(g(0),g(val))),5.6,abs(g(val)-g(0)),
                                 fc=BLUE if val>0 else ORANGE,ec='none',zorder=2))
    for i,name in enumerate(('Low','High','Short','Long')):
        p.label((x(i*4)+x(i*4+3))/2,144,name,9,INK,'center')
    for i,name in enumerate(('Friction','Delay')):
        p.line(x(i*8)-3,151,x(i*8+7)+3,151,RULE,.6)
        p.label((x(i*8)+x(i*8+7))/2,160,name,9,INK,'center')

    start=204
    p.label(start,7,'(b)  Successes in 1,536 slots',10.4,bold=True)
    p.label(start,25,'Rule',9,bold=True)
    p.label(289,25,'Trials',9,align='right',bold=True)
    p.label(316,25,'Jobs',9,align='right',bold=True)
    p.label(358,25,'Hits',9,align='right',bold=True)
    p.label(420,25,'Gap (pp)',9,align='center',bold=True)
    p.line(start,33,476,33,RULE,.7)
    p.field(start,34,161,19,'#ebf3f8')
    sc=scale(-1,9,370,445)
    for t in (0,2,4,6,8):
        p.line(sc(t),53,sc(t),150,INK if t==0 else GRID,.75 if t==0 else .5)
        p.label(sc(t),160,tick(t),9,INK,'center')
    p.line(370,150,445,150,INK,.6)
    methods=[('guard','Endpoints',BLUE), ('four','Endpoints',ORANGE), ('fixed','Fixed angle',INK),
             ('direction_pair','Hit/miss only',INK), ('nearest','Nearest table',TEAL), ('random','Random pair',TEAL)]
    for i,(key,name,c) in enumerate(methods):
        yy=44+19*i
        r=m[key]
        p.label(start+1,yy,name,9,c,bold=i<2)
        for xx,k in [(289,'tests_per_table'),(316,'jobs_per_table'),(358,'delivered')]:
            p.label(xx,yy,tick(float(r[k])),9,INK,'right',bold=i==0)
        if i==0:
            p.label(420,yy,'Reference',9,BLUE,'center')
        else:
            p.interval(sc,yy,{k:r[k+'_pp'] for k in ['lo','mean','hi']},c)
            p.label(476,yy,pretty(r['mean_pp'],True),9,c,'right')
    p.line(start,72.5,476,72.5,RULE,.5)
    p.line(start,110.5,476,110.5,RULE,.5)
    p.output('endpoint')

if __name__=='__main__':
    draw()
