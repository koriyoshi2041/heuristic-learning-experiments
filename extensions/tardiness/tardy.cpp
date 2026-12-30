// Solve single-machine weighted tardiness using only jobs, no reference values.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
using namespace std;
using V=vector<int>;
int n,p[110],w[110],d[110],budget;
mt19937 rnd;
double logratio[110];
int score(const V& a){
 int c=0,s=0;
 for(int i:a){c+=p[i];s+=w[i]*max(0,c-d[i]);}
 return s;
}
V atc(double k){
 int t=0,r=accumulate(p,p+n,0);
 V free(n),a;
 iota(free.begin(),free.end(),0);
 while(free.size()){
   int b=-1; double bs=-1e20;
   for(int j=0;j<(int)free.size();j++){
     int i=free[j];
     double s=logratio[i]-max(0,d[i]-p[i]-t)*double(free.size())/(k*r);
     if(s>bs){b=j;bs=s;}
   }
   int i=free[b]; a.push_back(i);
   r-=p[i];t+=p[i];swap(free[b],free.back());free.pop_back();
 }
 return a;
}
V edd(){V a(n);iota(a.begin(),a.end(),0);sort(a.begin(),a.end(),[](int x,int y){return d[x]!=d[y]?d[x]<d[y]:x<y;});return a;}
V insert(V a,int i,int j){
 int x=a[i];a.erase(a.begin()+i);a.insert(a.begin()+j,x);return a;
}
struct Search{
 int best=1000000000,used=0;V incumbent;
 vector<pair<int,int>> trace;
 int evaluate(const V&a){
   int s=score(a);++used;
   if(s<best){best=s;incumbent=a;trace.emplace_back(used,best);}
   return s;
 }
 void common(){
   for(double k:{2.,0.15,0.3,0.5,0.7,1.,1.4,2.8,4.,6.,10.,16.,32.,0.05,1e12})evaluate(atc(k));
   evaluate(edd());
 }
 void vnd(bool shortfirst){
   V a=incumbent;
   int cur=best,phase=0;
   vector<pair<int,int>> moves;
   for(int h=1;h<n;h++)for(int i=0;i<n-h;i++){moves.emplace_back(i,i+h);moves.emplace_back(i+h,i);}
   while(used<budget && best){
     if(!shortfirst)shuffle(moves.begin(),moves.end(),rnd);
     bool changed=false;
     for(auto [i,j]:moves){
       if(phase==1 && i>j)continue;
       V b=a;if(phase==0)b=insert(b,i,j);else swap(b[i],b[j]);
       int s=evaluate(b);
       if(used==budget || best==0)return;
       if(s<cur){cur=s;a=b;changed=true;break;}
     }
     if(changed)phase=0;
     else if(phase==0)phase=1;
     else {
       a=incumbent;
       for(int k=0;k<3;++k)swap(a[rnd()%n],a[rnd()%n]);
       cur=evaluate(a);phase=0;
     }
   }
 }
 // Use an EDD chain and a Smith chain. For two fixed chains, a prefix
 // completion time depends only on the two prefix lengths, not the merge.
 int mergeChains(const V& e,const V& l,V& out){
   int x=e.size(),y=l.size(),D[101][101],t[101],q[101];
   bool prev[101][101];
   t[0]=q[0]=D[0][0]=0;
   for(int i=1;i<=x;i++)t[i]=t[i-1]+p[e[i-1]];
   for(int j=1;j<=y;j++)q[j]=q[j-1]+p[l[j-1]];
   for(int i=0;i<=x;i++)for(int j=0;j<=y;j++)if(i+j){
     int c=t[i]+q[j];
     int a=i?D[i-1][j]+w[e[i-1]]*max(0,c-d[e[i-1]]):1000000000;
     int b=j?D[i][j-1]+w[l[j-1]]*max(0,c-d[l[j-1]]):1000000000;
     prev[i][j]=a<=b;D[i][j]=min(a,b);
   }
   out.resize(n);
   for(int i=x,j=y;i+j;){
     int k=i+j-1;
     out[k]=prev[i][j]?e[--i]:l[--j];
   }
   return D[x][y];
 }
 void mergeSearch(int method){
   V E=edd(),L=E,a=incumbent,late(n);
   sort(L.begin(),L.end(),[](int i,int j){int q=w[i]*p[j]-w[j]*p[i];return q?q>0:i<j;});
   int t=0;
   for(int i:a){t+=p[i];late[i]=t>d[i];}
   V current=late;
   int base=1000000000,stale=0;
   auto assess=[&](V &mask){
     V e,l,b;
     for(int i:E)if(!mask[i])e.push_back(i);
     for(int i:L)if(mask[i])l.push_back(i);
     // Charge every candidate for every transition and the full audit score.
     int charge=1+(n+2*int(e.size()*l.size())+n-1)/n;
     if(used+charge>budget)return false;
     used+=charge-1;
     int value=mergeChains(e,l,b);
     assert(value==score(b));
     int s=evaluate(b);
     if(s<base){
       current=mask;base=s;stale=0;
     }
     return true;
   };
   if(!assess(late))return;
   while(best && used<budget){
     V perm(n);iota(perm.begin(),perm.end(),0);
     shuffle(perm.begin(),perm.end(),rnd);
     if(method>=4){
       // Search the boundary of costly delays first.
       stable_sort(perm.begin(),perm.end(),[&](int i,int j){
         double u=current[i]?logratio[i]:-logratio[i];
         double v=current[j]?logratio[j]:-logratio[j];
         return u>v;
       });
     }
     int old=base;
     for(int i:perm){
       V mask=current;mask[i]^=1;
       if(!assess(mask))return;
       if(!best)return;
     }
     if(old==base || ++stale>2){

       for(int k=0;k<n;k++){
         int i=rnd()%n,j=rnd()%n;
         if(current[i]==current[j])continue;
         V mask=current;mask[i]^=1;mask[j]^=1;
         if(!assess(mask))return;
         if(!best)return;
       }
     }
   }
 }
 void shuffleSearch(int method){
   int stale=0;
   while(used<budget && best){
     V e,l,b,a=incumbent;
     int t=0;
     bool normalized=method==6 && (stale==0 || rnd()%4==0);
     for(int i:a){
       t+=p[i];
       if((normalized && t<=d[i]) || (!normalized && rnd()%2))e.push_back(i);
       else l.push_back(i);
     }
     if(normalized){
       sort(e.begin(),e.end(),[](int i,int j){return d[i]!=d[j]?d[i]<d[j]:i<j;});
       if(rnd()%2)sort(l.begin(),l.end(),[](int i,int j){int q=w[i]*p[j]-w[j]*p[i];return q?q>0:i<j;});
     }
     int charge=1+(n+2*int(e.size()*l.size())+n-1)/n;
     if(used+charge>budget)return;
     used+=charge-1;
     int value=mergeChains(e,l,b);
     int old=best,s=evaluate(b);
     assert(value==s);
     if(s==old)incumbent=b;
     if(s<old)stale=0;else stale++;
   }
 }
 void fewSearch(int method){
   int stale=0,cur=best;V a=incumbent;
   while(used<budget && best){
     V e,l,b; V ids(n);iota(ids.begin(),ids.end(),0);
     int count=method==7 ? 1: (1+rnd()%4);
     for(int k=0;k<count;k++)swap(ids[k],ids[k+rnd()%(n-k)]);
     if(method>=11){
       int t=0;V late,early;
       for(int i:a){
         t+=p[i];
         if(t>d[i])late.push_back(i);else early.push_back(i);
       }
       if(!late.empty() && !early.empty() && rnd()%3){
         ids[0]=late[rnd()%late.size()];
         count=2;
         ids[1]=early[rnd()%early.size()];
         if(rnd()%2){
           int r=early[rnd()%early.size()];
           if(logratio[r]<logratio[ids[1]])ids[1]=r;
         }
       }
     }
     V mask(n);
     for(int k=0;k<count;k++)mask[ids[k]]=1;
     for(int i:a)(mask[i]?l:e).push_back(i);
     shuffle(l.begin(),l.end(),rnd);
     int charge=1+(n+2*int(e.size()*l.size())+n-1)/n;
     if(used+charge>budget)return;
     used+=charge-1;
     int value=mergeChains(e,l,b);
     int old=best,s=evaluate(b);
     assert(value==s);
     if(method>=10){
       if(s<=cur){a=b;cur=s;}
       if(stale>n/2){
         a=incumbent;
         for(int k=0;k<1+int(rnd()%3);k++)a=insert(a,rnd()%n,rnd()%n);
         cur=1000000000;stale=0;
       }
     }else if(s<=old)a=b;
     if(s<old)stale=0;else stale++;
     if(method==9 && stale>n){
       a=incumbent;
       for(int k=0;k<2;k++)a=insert(a,rnd()%n,rnd()%n);
       stale=0;
     }
   }
 }
 void focus(int method){
   V a=incumbent,late,early,near;
   int cur=best,stale=0;bool update=true;
   auto ready=[&](){
     late.clear();early.clear();near.clear();
     int t=0;
     for(int k=0;k<n;k++){
       int i=a[k];t+=p[i];
       if(t>d[i])late.push_back(k);else early.push_back(k);
       if(abs(t-d[i])<=130)near.push_back(k);
     }
     update=false;
   };
   auto sample=[&](const V& v){return v.empty()?int(rnd()%n):v[rnd()%v.size()];};
   while(used<budget && best){
     if(update)ready();
     int x=rnd()%n,y=rnd()%n;
     if(method>=16 && rnd()%5!=0){
       x=sample(near);
       y=sample((rnd()%2)?late:early);
       if(method>=17 && rnd()%3==0){
         x=sample(early);y=sample(late);
       }
       if(rnd()%2)swap(x,y);
     }
     if(x==y)y=(x+1)%n;
     V b=a;
     if(rnd()%2)swap(b[x],b[y]);else b=insert(b,x,y);
     if(method>=18 && rnd()%3==0){
       int t=0,j=0;
       for(int k=0;k<=n;k++){
         if(k<n)t+=p[b[k]];
         if(k==n || t>d[b[k]]){
           sort(b.begin()+j,b.begin()+k,[](int i,int h){return d[i]<d[h];});j=k+1;
         }
       }
     }
     int s=evaluate(b);
     if(s<=cur){if(s<cur)stale=0;a=b;cur=s;update=true;}
     if(++stale>5*n){
       a=incumbent;
       for(int k=0;k<2;k++)swap(a[rnd()%n],a[rnd()%n]);
       cur=1000000000;stale=0;update=true;
     }
   }
 }
 void run(int method){
   common();
   if(method==1 || method==2)vnd(method==2);
   if((method==3 || method==4) && best)mergeSearch(method);
   if((method==5 || method==6) && best)shuffleSearch(method);
   if(method>=15 && best)focus(method);
   if(method>=12 && method<=14 && best){
     int total=budget;
     budget/=method==12?4:2;
     vnd(method==14);
     budget=total;
   }
   if(method>=7 && method<=14 && best)fewSearch(method);
   if(method>=3 && best && used<budget)vnd(true);
   cout<<used<<" "<<best;
   for(auto x:incumbent)cout<<" "<<x+1;
   for(auto [i,s]:trace)cout<<" "<<i<<" "<<s;
   cout<<"\n";
 }
};
int main(){
 int method,seed;
 while(cin>>n>>budget>>method>>seed){
   assert(n<=100 && budget>=16);
   rnd.seed(seed);for(int i=0;i<n;i++)cin>>p[i];
   for(int i=0;i<n;i++){cin>>w[i];logratio[i]=log(double(w[i])/p[i]);}
   for(int i=0;i<n;i++)cin>>d[i];
   Search().run(method);
 }
}
