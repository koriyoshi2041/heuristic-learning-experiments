import numpy as a,mujoco as m
from math import cos,sin,pi,atan2
from scipy.spatial.transform import Rotation as R
r=range
l=a.linalg
u=a.array
h=u([-.2024,.9242,-.5007,.1779,.6717,-.3098,.034,.034,.2024,.9242,-.5007,-.1779,.6717,.3098,.034,.034])
Z=[[0,-1,0],[-1,0,0],[0,0,-1]]
def X(b):return b.xmat.reshape(3,3)
def E(t,y='z'):return R.from_euler(y,t).as_matrix()
def play(t,M,d):
 b=d.body;A=d.ctrl.copy();H=A.copy();j=t=='jepa';c=t=='cube';e=t=='airpods';s=e+0
 def I(p,T,q=None,i=None):
  i=s if i==None else i;k=8*i;z=slice(k,k+6);D=m.MjData(M);Q=D.qpos[z];Q[:]=h[z]if q is None else q;B=D.body('LR'[i]+'tool');J=a.zeros((6,M.nv))
  for _ in r(36):
   m.mj_kinematics(M,D);P=X(B);w=B.xpos+.13*P[:,2];v=a.r_[p-w,R.from_matrix(T@P.T).as_rotvec()]
   if v@v<1e-15:break
   m.mj_comPos(M,D);m.mj_jac(M,D,J[:3],J[3:],w,B.id);F=J[:,z];Y=l.solve(F.T@F+a.eye(6)*1e-5,F.T@v);Q[:]=a.clip(Q+Y/max(1,max(abs(Y))/.4),*M.jnt_range[z].T)
  return Q
 def f(q,w,n,i=None):
  k=8*(s if i==None else i);B=A.copy();B[k:k+8]=[*q,w,w];v=B-A;g=max(abs(v))
  if j or e:n=max(n,int(g*11 if j else g/.14)+1)
  for y in a.linspace(0,1,n)if c else r(1,n+1):
   x=y if c else y/n;U=A+v*(.5-.5*cos(y*pi/n))if j else A+v*x*x*(3-2*x);yield U
  A[:]=B if c or j else U;yield from[A]*(3*j+5*c)
 if j:
  while 1:
   W=1
   for F,B in enumerate('JEPA'):
    B=b(B);T=X(B);p=B.xpos;G=u([.089*(F-1.5),-.092,.012])
    def K():return atan2(T[1,0],T[0,0])
    if l.norm(p-G)<.014 and abs(K())<.22:continue
    W=0;yield from[A]*5;s=F//2
    def N(P,t,z):
     a,b=cos(t),sin(t);x,y=P[:2]+u([[a,-b],[b,a]])@(u([[19,6],[-19,17],[-18,-18],[-19.7,-25]][F])*.001);t-=pi/2;t-=.318*(F==3);a,b=cos(t),sin(t);return I([x,y,z],[[a,b,0],[b,-a,0],[0,0,-1]])
    if T[2,2]<.6:
     g=T[:,2].copy();k=p+T@[.019,-.02,0]
     for i,z,n in[(.038,.084,17),(.038,.045,7),(-.038,.045,7),(-.035,.09,10)]:x,y,_=k+i*g;yield from f(I([x,y,z],Z),.001,n)
     continue
    w=[.013,.011][F==3];P=p.copy();D=N(P,K(),.069);L=N(P,K(),.012);U=N(G,0,.069);V=N(G,0,.014);yield from f(D,w,18)
    if l.norm(p-P)>.004:break
    for k in[(L,w,10),(L,.002,6),(D,.002,12),(U,.002,25),(V,.002,12),(V,w,6),(U,w,10)]:yield from f(*k)
    if F==1:yield from f(h[:6],.027,19)
   if W:yield from[A]*5
 if c:
  B=b(t)
  def N(z):T=X(B);x,y,_=B.xpos-.013*T[:,0];return I([x,y,z],T*[1,-1,-1],[-.7,1.8,-1.2,0,1,-2])
  T=-.2555,1.6546,-.9174,-.9083,.9427,-1.2596;P=.1535,1.6027,-.9517,1.0135,1.1154,-1.947;Q=.2689,1.6744,-.9193,1.106,.9824,-1.9983;S=*Q[:5],-.4275
  o=.044;g=.022;yield from f(N(.085),o,38);D=N(.085);L=N(.0315)
  for k in[(D,o,12),(L,o,16),(L,g,8),(D,g,18),(T,g,30),(P,o,38,1),(Q,o,15,1),(Q,g,8,1),(S,g,34,1),(S,o,8,1),((*P[:5],-.3762),o,15,1),(H[8:14],o,32,1),(D,g,38),(L,g,18),(L,o,8),(D,o,20),(H[:6],o,38)]:yield from f(*k)
 elif e:
  C=b('case').xpos.copy();B=b('ear');T=X(B);Y=[1,-1,-1]
  def z(y,v,n):return f(I(C+[-.038,y,v],E(-.72,'y')*Y,None,0),.0005,n,0)
  yield from z(.006,.088,18);yield from z(.017,.088,6)
  def N():P=B.xpos+.005*T[:,0];P[2]=.0103;return P,E(a.arctan2(-T[1,0],-T[0,0]))
  D,U=N();o=.017;g=.005
  if D[0]-C[0]<.147:
   F=U*[-1,1,-1]@E(.2*(D[0]-C[0]<.11),'y');P=[.169,-.057]
   for p,w,n in[(D+[0,0,.05],o,21),(D,o,14),(D,g,8),(D+[0,0,.03],g,11),(P+[.04],g,17),(P+[.011],g,12),(P+[.011],o,8),(P+[.073],o,18)]:yield from f(I(p,F),w,n)
   D,U=N()
  F=U*Y@E(.46,'y');L=I(D+[0,0,.07],F);Q=I(D,F,L)
  for k in[(L,o,25),(Q,o,18),(Q,g,8),(L,g,21)]:yield from f(*k)
  F=E(2.38)@E(pi/2+.46,'y');S=d.site('R');K=X(S).T;J=F@K@T;V=C+[-.0155,0,.0347]+.004*J[:,2]+.014*J[:,0]*[1,1,0]-F@(K@(B.xpos-S.xpos));P=I(V+[0,0,.08],F,[.8,1.7,-.45,0,-.4,0]);W=I(V,F,P)
  yield from f((L+P)/2-[0,.37,0,0,0,0],g,30);yield from f(P,g,30)
  for v,n in[(.023,18),(.007,7),(0,7)]:yield from f(I(V+[0,0,v],F,W),g,n)
  for k in[(W,g,4),(W,.011,9),(P,.011,26),(h[8:14],.025,28)]:yield from f(*k)
  yield from z(.01,.142,14);yield from f(h[:6],.02,20,0);s=0
  while 1:
   if b('lid').xmat[8]<.1:yield A;continue
   for y,v,n in[(.065,.14,24),(.052,.082,16),(-.002,.082,18),(-.009,.057,10),(-.01,.13,20)]:yield from f(I(C+[.005,y,v],E(.34,'x')@Z),.001,n)
   yield from f(h[:6],.03,23)
 else:
  for s,B in enumerate(('pen','red')):
   def N(p,v,t,q=None):x,y=v[:2]/l.norm(v[:2]);w=[-y,x,0];z=[x*a.sin(t),y*a.sin(t),-a.cos(t)];return I(p,u([a.cross(w,z),w,z]).T,q)
   i=1-2*s;B=b(B);g=.001
   for _ in r(2):
    for z,n in[(.0558,32),(.04,6),(.0108,8)]:v=X(B)[:,0].copy();p=B.xpos+.049*v;p[2]=z;D=N(p,v,-.28);yield from f(D,.026,n)
    yield from f(D,g,9);yield from f(N(p+[0,0,.045],v,-.28),g,16)
    if B.xpos[2]>.03:break
   V=u([-.114*i,0,.18]);W=b('LR'[s]+'base').xpos;D=N(V,V-W,.42);yield from f(D,g,44);J=b('cup').xpos+[-i*.014,i*.004,.24];K=J-W;T=pi/2-.28;Q=N(J,K,T,[-.68*i,1.3,-.5,0,-.6,0]);yield from f(Q,g,44)
   for v in a.linspace(.24,.135,31)[1:]:J[2]=v;Q=N(J,K,T,Q);yield from f(Q,g,1)
   yield from f(Q,.018,12)
   for v in a.arange(1,21)/20:Q=N(J-v*a.r_[.04*K[:2]/l.norm(K[:2]),-.03],K,T,Q);yield from f(Q,.019,1)
   yield from f(D,.024,30);yield from f(h[s*8:s*8+6],.034,25)
 while 1:yield A
