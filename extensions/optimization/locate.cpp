#include <algorithm>
#include <cassert>
#include <cstdio>
#include <vector>
#include <numeric>
#include <queue>
#include <ctime>
#include <random>
using namespace std;
using I=long long;
using V=vector<int>;
constexpr I inf=1LL<<50;
int n,m,P,mode,steps,starts,builds,scans;
long budget;
clock_t t0;
mt19937 gen;
vector<vector<I>> price;
vector<I> fee,first,second,extra;
V centres,owner,best,opened,order;
I cost,low=1LL<<61;
bool done(){return clock()-t0>=budget;}
void calc(){
 cost=0;fill(first.begin(),first.end(),inf);fill(second.begin(),second.end(),inf);fill(opened.begin(),opened.end(),0);
 for(int j:centres){
  assert(!opened[j]);opened[j]=1;cost+=fee[j];
  for(int i=0;i<m;i++){
   I v=price[j][i];
   if(v<first[i])second[i]=first[i],first[i]=v,owner[i]=j;
   else if(v<second[i])second[i]=v;
  }
 }
 cost=accumulate(first.begin(),first.end(),cost);
 if(cost<low&&!centres.empty()&&(!P||centres.size()==P))low=cost,best=centres;
}
// Lazy greedy. Old improvements are upper bounds after each addition.
I improvement(int j){
 I val=-fee[j];for(int i=0;i<m;i++)val+=max(0LL,first[i]-price[j][i]);return val;
}
void build(bool varied){
 builds++;calc();
 priority_queue<pair<I,int>> heap;for(int j:order)if(!opened[j])heap.push({improvement(j),j});
 while(!heap.empty()&&(!P||centres.size()<P)){
  while(true){
   auto [v,j]=heap.top();heap.pop();I now=improvement(j);
   if(heap.empty()||now>=heap.top().first){
    if(!P&&now<=0)return;
    if(varied&&heap.size()>1&&gen()%4==0){
     int w=heap.top().second;heap.pop();I other=improvement(w);
     if(!centres.empty() && other>0 && other*10>=now*8)heap.push({now,j}),j=w;
     else heap.push({other,w});
    }
    centres.push_back(j);for(int i=0;i<m;i++)first[i]=min(first[i],price[j][i]);break;
   }
   heap.push({now,j});
  }
 }
}
struct Move{I gain=0;int out=-1,in=-1;};
void apply(Move z){
 I prev=cost;steps++;
 if(z.out!=-1)centres.erase(find(centres.begin(),centres.end(),z.out));
 if(z.in!=-1)centres.push_back(z.in);
 calc();assert(prev-cost==z.gain);
}
// One candidate insertion. All possible outgoing facilities share a base gain.
Move inspect(int q,Move z){
 scans++;I base=-fee[q];for(int j:centres)extra[j]=fee[j];
 for(int i=0;i<m;i++){
  I a=first[i],b=price[q][i];
  if(b<a)base+=a-b;
  else extra[owner[i]]-=min(second[i],b)-a;
 }
 if(!P&&base>z.gain)z={base,-1,q};
 for(int j:centres)if(base+extra[j]>z.gain)z={base+extra[j],j,q};
 return z;
}
void descent(bool eager){
 while(!done()){
  bool progress=false;Move z;
  if(!P&&centres.size()>1){
   for(int j:centres)extra[j]=fee[j];
   for(int i=0;i<m;i++)extra[owner[i]]-=second[i]-first[i];
   for(int j:centres)if(extra[j]>z.gain)z={extra[j],j,-1};
  }
  shuffle(order.begin(),order.end(),gen);
  for(int j:order)if(!opened[j]){
   z=inspect(j,z);
   if(eager&&z.gain>0){apply(z);z={};progress=true;}
   if(!(scans%32)&&done())break;
  }
  if(z.gain>0)apply(z);else if(!progress)return;
 }
}
void kick(){
 centres=best;
 int k=centres.size();int width=min({k,n-k,2+int(gen()%max(1,min(k/3,15)))});
 shuffle(centres.begin(),centres.end(),gen);
 if(mode==5||mode==6){
  width=min(width,2+int(gen()%4));
  if(mode==5 && k>=4){
    int anchor=centres.back();vector<I> near(n,inf);
    for(int j:centres)for(int i=0;i<m;i++)near[j]=min(near[j],price[anchor][i]+price[j][i]);
    sort(centres.begin(),centres.end()-1,[&](int a,int b){return near[a]>near[b];});
  }
 }
 centres.resize(k-width);calc();
 if(mode==3||mode==4){
  if(mode==4&&gen()%2==0){
   for(int j:order)if(!opened[j]){centres.push_back(j);break;}
  }
  build(true);
 }else for(int j:order)if(!opened[j]&&centres.size()<k)centres.push_back(j);
}
int main(int argc,char**argv){
 mode=atoi(argv[1]);gen.seed(atoi(argv[2]));budget=atof(argv[3])*CLOCKS_PER_SEC/1000;
 int dims[3];assert(fread(dims,4,3,stdin)==3);n=dims[0];m=dims[1];P=dims[2];
 price.assign(n,vector<I>(m));fee.resize(n);assert(fread(fee.data(),8,n,stdin)==n);
 for(auto& a:price)assert(fread(a.data(),8,m,stdin)==m);
 t0=clock();order.resize(n);iota(order.begin(),order.end(),0);
 first.resize(m);second.resize(m);extra.resize(n);owner.resize(m);opened.resize(n);
 do {
  shuffle(order.begin(),order.end(),gen);starts++;
  if(starts==1||mode==0||starts%13==0){centres.clear();build(starts!=1);}
  else kick();
  calc();assert(!centres.empty());descent(mode>=2);
 }while(!done());
 double elapsed=(clock()-t0)*1000./CLOCKS_PER_SEC;
 centres=best;calc();assert(cost==low);
 printf("%lld %.3f %d %d %d %d\n",low,elapsed,steps,starts,builds,scans);
 for(int x:best)printf("%d ",x);puts("");
}
