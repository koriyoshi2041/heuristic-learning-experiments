#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <ctime>
#include <iostream>
#include <vector>
#include <random>
#include <numeric>
using namespace std;
using V=vector<int>;
using Pair=pair<int,int>;
using Graph=vector<vector<Pair>>;
int n,m,mode,steps=0,restarts=0,top,offset,S,score,record=-100000000,previous,incumbent;
Graph adj;
mt19937 gen;
int pick(int k){return gen()%k;}
V a,best,gain,loc,ban,seq;
vector<V> bucket;
clock_t startT,deadline;
bool done(){return clock()>=deadline;}
void save(){
 if(score>record){record=score;best=a;previous=steps;}
}
int cost(const V& x){
 int v=0;
 for(int i=0;i<n;i++)for(auto [j,w]:adj[i])if(i<j&&x[i]!=x[j])v+=w;
 return v;
}
void insertB(int i){
 int g=gain[i]+offset;loc[i]=bucket[g].size();bucket[g].push_back(i);
 top=max(g,top);
}
void removeB(int i){
 auto& b=bucket[gain[i]+offset];loc[b.back()]=loc[i];b[loc[i]]=b.back();b.pop_back();
}
void init(){
 score=cost(a);save();top=-1;
 for(auto& v:bucket)v.clear();
 for(int i=0;i<n;i++){
   int g=0;for(auto [j,w]:adj[i])g+=w*a[i]*a[j];
   gain[i]=g;ban[i]=0;insertB(i);
 }
}
void flip(int i){
 steps++;removeB(i);score+=gain[i];gain[i]=-gain[i];insertB(i);a[i]*=-1;
 for(auto [j,w]:adj[i]){removeB(j);gain[j]+=2*w*a[i]*a[j];insertB(j);}
 save();
}
int bestmove(){
 while(bucket[top].empty())--top;
 for(int t=top;t>=0;--t)if(bucket[t].size()){
   auto& b=bucket[t];int x=pick(b.size());
   for(int j=0;j<b.size();j++){
     int i=b[x];if(steps>=ban[i] || score+gain[i]>record)return i;
     if(++x==b.size())x=0;
   }
 }
 return pick(n);
}
void randomize(){for(int&v:a)v=pick(2)*2-1;}
void perturb(){
 a=best;
 int count=n/40+pick(n/10+1);
 for(int k=0;k<count;k++)a[pick(n)]*=-1;
}
// Rank-three unit vectors, followed by a random hyperplane rounding.
using F=array<double,3>;
void relax(){
 vector<F> p(n);
 normal_distribution<double> N;
 auto unit=[](F& x){double r=0;for(double v:x)r+=v*v;if(r>1e-24)for(double &v:x)v/=sqrt(r);};
 for(auto&x:p){for(double&v:x)v=N(gen);unit(x);}
 for(int it=0;it<30&&!done();it++){
   shuffle(seq.begin(),seq.end(),gen);
   for(int i:seq){
     F x={};for(auto [j,w]:adj[i])for(int k=0;k<3;k++)x[k]-=p[j][k]*w;
     unit(x);for(int k=0;k<3;k++)x[k]=1.65*x[k]-.65*p[i][k];
     unit(x);p[i]=x;
   }
 }
 V current(n);int bestc=-1000000000;
 for(int z=0;z<10 && (z==0||!done());z++){
   F x={N(gen),N(gen),N(gen)};
   for(int i=0;i<n;i++)current[i]=inner_product(x.begin(),x.end(),p[i].begin(),0.)>0?1:-1;
   int c=cost(current);if(c>bestc)a=current,bestc=c;
 }
}
// Disagreement components of two cuts have independent contributions.
int merges=0,accepted=0,delta=0;
void fuse(V right){
 if(inner_product(a.begin(),a.end(),right.begin(),0)<0)for(int &z:right)z=-z;
 int was=cost(a);V seen(n),component;merges++;
 for(int i=0;i<n;i++)if(a[i]!=right[i]&&!seen[i]){
   component.clear();component.push_back(i);seen[i]=1;int diff=0;
   for(int h=0;h<(int)component.size();h++){
     int v=component[h];
     for(auto [j,w]:adj[v]){
       if(a[j]==right[j])diff+=w*a[j]*a[v];
       else if(!seen[j])component.push_back(j),seen[j]=1;
     }
   }
   if(diff>0||(!diff&&pick(2)))for(int v:component)a[v]=-a[v];
 }
 int now=cost(a);assert(now>=was && now>=cost(right));delta+=now-was;accepted+=now>was;
}
void trial(){
 randomize();init();incumbent=score;
 while(!done()){
   restarts++;
   if(mode>=4){
     if(restarts==1 || (mode==4 && restarts%4==1))relax();
     else if(restarts%7==0)randomize();
     else perturb();
   }
   else if(mode==2 && restarts==1)relax();
   else if(mode==3 && restarts%4==1)relax();
   else if(restarts!=1){
     if(mode==0||restarts%7==0)randomize();else perturb();
   }
   init();previous=steps;
   int wait=max(350,n/2),localmax=score;V candidate=a;
   if(mode==6)wait=max(500,n/4);
   while(steps-previous<wait && !done()){
     for(int z=0;z<16;z++){
       int i=bestmove();flip(i);if(mode>=4 && score>localmax)candidate=a,localmax=score;ban[i]=steps+max(7,n/60)+pick(9);
     }
   }
   if(mode>=4&&!done()){
     a=candidate;fuse(best);score=cost(a);save();
   }
 }
}
int main(int argc,char**argv){
 cin>>n>>m;gen.seed(atoi(argv[2]));mode=atoi(argv[1]);adj.resize(n);
 V id(n);iota(id.begin(),id.end(),0);shuffle(id.begin(),id.end(),gen);
 for(int k=0;k<m;k++){
   int i,j,w;cin>>i>>j>>w;assert(i!=j&&abs(w)==1);
   i=id[i-1];j=id[j-1];adj[i].push_back({j,w});adj[j].push_back({i,w});
 }
 startT=clock();deadline=startT+atof(argv[3])*CLOCKS_PER_SEC/1000;
 for(auto& r:adj)offset=max(int(r.size()),offset);
 bucket.resize(offset*2+1);a.resize(n);ban.resize(n);gain.resize(n);loc.resize(n);seq.resize(n);iota(seq.begin(),seq.end(),0);
 trial();
 double ms=(clock()-startT)*1000./CLOCKS_PER_SEC;assert(cost(best)==record);
 cout<<record<<" "<<steps<<" "<<restarts<<" "<<ms<<" "<<incumbent<<" "<<merges<<" "<<accepted<<" "<<delta<<endl;
 for(int i:id)cout<<(best[i]>0);cout<<endl;
}
