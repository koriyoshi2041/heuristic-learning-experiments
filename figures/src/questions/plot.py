"""Rebuild the maps and horizon contrasts from the audited binary feedback replay."""
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.colors import ListedColormap
from verify import delivered, routes, codes, miss, draws

p=Path(__file__).resolve().parents[2]/"plates"
w,h=478.8,141
navy,grey,teal,blue,dark,orange="#162735","#162735","#087c71","#185988","#bfd1dc","#b94821"
font=next(k for k in ["Arial","Helvetica","Liberation Sans","DejaVu Sans"] if k in {x.name for x in font_manager.fontManager.ttflist})
mpl.rcParams.update({"font.family":font,"font.size":9,"text.color":navy,"pdf.fonttype":42,"axes.unicode_minus":True})
fig=plt.figure(figsize=(w/72,h/72),facecolor="white")
def txt(x,y,s,sz=9.1,c=navy,b=False,a="left"):
    fig.text(x/w,1-y/h,s,ha=a,va="center",color=c,fontsize=sz,fontweight="bold" if b else "normal")
def box(x,y,a,b):
    return fig.add_axes([x/w,1-(y+b)/h,a/w,b/h])
txt(1,7,"(a)  Stroke by trial outcome",10,b=True)
txt(255,7,"(b)  Gain over fixed policy (pp)",10,b=True)

cnt=np.bincount(codes["pair"][miss],minlength=4)
for i in range(4):
    x=1+60*i
    label=("Yes" if i//2 else "No")+", "+("yes" if i%2 else "no")
    txt(x+26,28,label,9,b=True,a="center")
    ax=box(x,39,52,65)
    grid=np.array([v=="T" for v in routes["pair",i]]).reshape(10,8)
    ax.pcolormesh(grid,cmap=ListedColormap([dark,teal]),edgecolors="white",linewidth=.33,vmin=0,vmax=1)
    ax.axis("off")
    txt(x+26,114,f"{cnt[i]} tables",9,a="center")
for x,c,t in [(34,dark,"Direct shot"),(132,teal,"Tap + hit")]:
    fig.add_artist(mpl.patches.Rectangle((x/w,5/h),9/w,8/h,color=c,lw=0,transform=fig.transFigure))
    txt(x+14,132,t)

ax=box(276,25,194,78)
ax.axhline(0,color=grey,lw=1)
ax.set_xlim(7,105);ax.set_ylim(-6.6,7.5)
ax.set_xticks([16,32,48,64,96]);ax.set_yticks([-5,0,5])
for k in [-5,5]:ax.axhline(k,color="#dee6eb",lw=.7)
for e in ax.spines.values(): e.set_visible(False)
ax.tick_params(length=0,pad=3,labelcolor=grey)
for k in ax.get_yticklabels():k.set_color(grey)
for n in [16,32,48,64,96]:
    delta=(delivered("pair",n)-delivered("pooled",n))*100/n
    lo,hi=np.quantile(delta[draws].mean(1),[.025,.975])
    value=delta.mean()
    color=blue if value>=0 else orange
    ax.plot([n,n],[lo,hi],lw=1.6,color=color)
    ax.scatter([n],[value],s=23,color=color,lw=.5,ec="white",zorder=4)
    ax.text(n,hi+.5 if n!=16 else lo-.38,f"{value:+.2f}".replace("-","−"),va="bottom" if n!=16 else "top",ha="center",color=color,fontsize=8.9,fontweight="bold")
txt(373,132,"Attempts per table",9.1,a="center")
fig.savefig(p/"questions.pdf",metadata={"Creator":"Matplotlib","CreationDate":None,"ModDate":None})
fig.savefig(p/"questions.png",dpi=260)
