#include <algorithm>
#include <cassert>
#include <iostream>
#include <ctime>
#include <numeric>
#include <vector>
#include <random>
using namespace std;
using V=vector<int>;
int n,m,cost,record=1<<29,mode,loops,removals,examined;
vector<V> cols,rows;
V fees,ncov,selected,best,taken,missing,loc,weights,cheap,allowed;
mt19937 gen;
clock_t start,stop;
int pick(int n){return gen()%n;}
void add(int s){
 assert(!taken[s]);taken[s]=1;cost+=fees[s];selected.push_back(s);
 for(int i:cols[s])if(!ncov[i]++){
  int q=missing.back();missing[loc[i]]=q;loc[q]=loc[i];missing.pop_back();
 }
}
void removeAt(int t){
 int s=selected[t];removals++;assert(taken[s]);taken[s]=0;cost-=fees[s];
 selected[t]=selected.back();selected.pop_back();
 for(int i:cols[s])if(!--ncov[i]){loc[i]=missing.size();missing.push_back(i);}
}
void prune(){
 shuffle(selected.begin(),selected.end(),gen);
 sort(selected.begin(),selected.end(),[&](int a,int b){return fees[a]<fees[b];});
 for(int t=int(selected.size())-1;t>=0;t--){
  bool ok=true;for(int i:cols[selected[t]])if(ncov[i]==1){ok=false;break;}
  if(ok)removeAt(t);
 }
 if(cost<record|| (cost==record && pick(3)==0))record=cost,best=selected;
}
// Standard greedy ratio and randomized restricted candidate selection.
void repair(bool initial){
 while(!missing.empty()){
  if(!initial && clock()>=stop)return;
  int u=missing[pick(missing.size())];
  if((mode==3||mode==4)&&!initial)for(int j=0;j<3;j++){
   int y=missing[pick(missing.size())];
   if(weights[y]>weights[u])u=y;
  }
  const V &cand=(initial||mode==0)?allowed:rows[u];
  int b=-1;double top=0;
  int noise=initial?0:pick(46);
  for(int j:cand){
   if(taken[j])continue;
   if(mode>=5&&!initial&&fees[j]>cheap[u]*(mode==6?3:2))continue;
   examined++;
   int gain=0;
   for(int i:cols[j])if(!ncov[i])gain+=(mode==3||mode==4)&&!initial?weights[i]:1;
   if(!gain)continue;
   double z=(100+pick(noise+1))*double(gain)/fees[j];
   if(z>top)top=z,b=j;
  }
  assert(b>=0);add(b);
 }
 prune();
}
void destroy(){
 if(loops%11==0||mode<2){
  while(!selected.empty())removeAt(selected.size()-1);
  for(int j:best)add(j);
 }
 int count=min((int)selected.size(),2+pick(max(1,int(selected.size())/3)));
 if(mode==7)count=min(count,2+pick(6));
 if(loops%37==0)count=selected.size();
 for(int a=0;a<count;a++)removeAt(pick(selected.size()));
 if(mode==4){
  for(int i:missing)weights[i]++;
  if(!(loops%20))for(int i=0;i<m;i++)weights[i]=(weights[i]+cheap[i]+1)/2;
 }
}
void prepare(){
 // Keep all columns whose cost could beat individually buying every row.
 cheap.assign(m,1000000);for(int i=0;i<m;i++)for(int j:rows[i])cheap[i]=min(cheap[i],fees[j]);
 weights=cheap;
 V keep(n);
 for(int j=0;j<n;j++){
  int sum=0;for(int i:cols[j])sum+=cheap[i];
  if(fees[j]<=sum)allowed.push_back(j),keep[j]=1;
 }
 for(auto &a:rows)a.erase(remove_if(a.begin(),a.end(),[&](int j){return !keep[j];}),a.end());
 ncov.assign(m,0);taken.assign(n,0);loc.resize(m);iota(loc.begin(),loc.end(),0);missing=loc;
}
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 mode=atoi(argv[1]);gen.seed(atoi(argv[2]));
 cin>>m>>n;fees.resize(n);cols.resize(n);rows.resize(m);for(auto& x:fees)cin>>x;
 for(int i=0;i<m;i++){
  int q;cin>>q;while(q--){int j;cin>>j;rows[i].push_back(--j);cols[j].push_back(i);}
 }
 start=clock();stop=start+atof(argv[3])*CLOCKS_PER_SEC/1000;
 prepare();repair(true);int initial=cost;
 while(clock()<stop){loops++;destroy();repair(false);}
 cout<<record<<" "<<(clock()-start)*1000./CLOCKS_PER_SEC<<" "<<loops<<" "<<initial<<" "<<allowed.size()<<" "<<examined<<" "<<removals<<"\n";
 for(int j:best)cout<<j<<" ";cout<<endl;
}
