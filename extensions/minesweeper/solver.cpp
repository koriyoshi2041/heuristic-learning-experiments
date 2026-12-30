// Input is exactly the visible board. 9 = closed, 10 = flagged.
#include <vector>
#include <algorithm>
#include <cmath>
#include <numeric>
#include <cassert>
using namespace std;
using Poly=vector<double>;
constexpr int N=480;
vector<int> adj[N];
struct Init{
 Init(){for(int i=0;i<N;i++)for(int j=0;j<N;j++)
    if(i!=j && abs(i/30-j/30)<2 && abs(i%30-j%30)<2)adj[i].push_back(j);}
} init;
struct Eq {vector<int> x;int b;};
Poly mult(const Poly& a,const Poly& b){
 Poly c(min(100,int(a.size()+b.size()-1)));
 for(int i=0;i<a.size();i++)if(a[i])
 for(int j=0;j<b.size()&&i+j<c.size();j++) c[i+j]+=a[i]*b[j];
 return c;
}
double coef(const Poly&a,const Poly&b,int k){
 double n=0;
 for(int j=max(0,k-int(b.size())+1);j<=k && j<a.size();j++) n+=a[j]*b[k-j];
 return n;
}
struct Component{
 vector<int> x,solution;
 Poly counts;
 vector<Poly> with;
 int nodes=0;
 bool count(vector<Eq>&eq,vector<int>*links){
   // Order by constraints about to close, then by degree.
   int left[N],r[N];
   for(int j=0;j<eq.size();j++){left[j]=eq[j].x.size();r[j]=eq[j].b;}
   int n=x.size();
   for(int j=0;j<n;j++){
     int best=0,id=j;
     for(int i=j;i<n;i++){
       int s=0;
       for(int k:links[x[i]])s+=(left[k]==1?1000:100/left[k]);
       if(s>best)best=s,id=i;
     }
     swap(x[j],x[id]);
     for(int k:links[x[j]])left[k]--;
   }
   for(int j=0;j<eq.size();j++)left[j]=eq[j].x.size();
   counts.resize(n+1);with.resize(n,Poly(n+1));solution.resize(n);
   auto solve=[&](auto&& solve,int d,int mines)->void{
     if(++nodes>180000)return;
     if(d==n){
       counts[mines]++;
       for(int i=0;i<n;i++)if(solution[i])with[i][mines]++;
       return;
     }
     auto &linksHere=links[x[d]];
     int lo=0,hi=1;
     for(int k:linksHere){
       if(!r[k])hi=0;
       if(r[k]==left[k])lo=1;
       --left[k];
     }
     for(int v=lo;v<=hi;v++){
       solution[d]=v;
       if(v)for(int k:linksHere)--r[k];
       solve(solve,d+1,mines+v);
       if(v)for(int k:linksHere)++r[k];
     }
     for(int k:linksHere)++left[k];
   };
   solve(solve,0,0);
   return nodes<=180000;
 }
};
extern "C" int act(const unsigned char *v,int ver,int *out,double *info){
 fill(info,info+8,0.);
 vector<int> unseen,links[N],interior;
 vector<Eq> eq;
 int mines=99,mark[N]={},n=0;
 auto add=[&](int i,bool flag){
   if(!mark[i]) out[n++]=mark[i]=(flag?-1:1)*(i+1);
 };
 for(int i=0;i<N;i++){
   if(v[i]==10){mines--;continue;}
   if(v[i]==9){unseen.push_back(i);continue;}
   if(!v[i])continue;
   Eq e={{},v[i]};
   for(int j:adj[i]){
     if(v[j]==9)e.x.push_back(j);
     if(v[j]==10)e.b--;
   }
   if(e.x.empty())continue;
   if(e.b==0||e.b==e.x.size())for(int j:e.x)add(j,e.b!=0);
   if(!n){
     for(int j:e.x)links[j].push_back(eq.size());
     eq.push_back(std::move(e));
   }
 }
 if(!mines)for(int i:unseen)add(i,0);
 if(n)return n;
 if(ver>=1){
   for(auto &a:eq)for(int k:links[a.x[0]]){
     auto &b=eq[k];
     if(a.x.size()>=b.x.size()||!includes(b.x.begin(),b.x.end(),a.x.begin(),a.x.end())) continue;
     int d=b.b-a.b;
     if(!d||d==b.x.size()-a.x.size())
       for(int i:b.x)if(!binary_search(a.x.begin(),a.x.end(),i))add(i,d!=0);
   }
   if(n){info[0]=1;return n;}
 }
 double risk[N]={};
 for(int i:unseen) {
   if(links[i].empty()){interior.push_back(i);risk[i]=double(mines)/unseen.size();}
   else for(int k:links[i])risk[i]+=double(eq[k].b)/eq[k].x.size()/links[i].size();
 }
 bool exact=ver>=2;
 if(exact){
   vector<Component> comps;
   bool visited[N]={};
   for(int i:unseen)if(!visited[i]&&!links[i].empty()){
     comps.emplace_back();
     Component &c=comps.back();
     c.x.push_back(i);visited[i]=true;
     for(int k=0;k<c.x.size();k++)
       for(int j:links[c.x[k]])for(int y:eq[j].x)
         if(!visited[y])c.x.push_back(y),visited[y]=true;
     info[4]=max(info[4],double(c.x.size()));
     if(!c.count(eq,links)){exact=false;break;}
   }
   if(exact){
     // Non-frontier closed cells contribute a binomial generating function.
     int k=comps.size(),m=interior.size();
     vector<Poly> pre(k+1),post(k+1);
     pre[0]={1.};post[k]={1.};
     for(int i=1;i<=min(m,mines);i++)post[k].push_back(post[k].back()*(m-i+1)/i);
     for(int i=0;i<k;i++)pre[i+1]=mult(pre[i],comps[i].counts);
     for(int i=k-1;i>=0;i--)post[i]=mult(post[i+1],comps[i].counts);
     double total=coef(pre[k],post[k],mines);
     assert(total>0); info[7]=total;
     for(int i=0;i<k;i++){
       auto other=mult(pre[i],post[i+1]);
       auto &c=comps[i];
       for(int j=0;j<c.x.size();j++){
         double a=coef(other,c.with[j],mines);
         risk[c.x[j]]=a/total;
         if(a==0){
           add(c.x[j],false);
           if(accumulate(c.with[j].begin(),c.with[j].end(),0.)>0)info[6]++;
         }
         // Test impossibility of safe placements by summing positive terms.
         else {
           bool possible=false;
           for(int t=0;t<c.counts.size()&&t<=mines;t++)
             if(mines-t<other.size()&&other[mines-t]>0&&c.counts[t]>c.with[j][t])possible=true;
           if(!possible){
             add(c.x[j],true);
             if(accumulate(c.with[j].begin(),c.with[j].end(),0.)<accumulate(c.counts.begin(),c.counts.end(),0.))info[6]++;
           }
         }
       }
     }
     if(m){
       double expected=0,safe=0;
       for(int i=0;i<post[k].size();i++)if(mines-i<pre[k].size()){
         double w=post[k][i]*pre[k][mines-i];
         expected+=w*i;safe+=w*(m-i);
       }
       for(int i:interior){
         risk[i]=expected/(m*total);
         if(!expected||!safe){add(i,!safe);info[6]++;}
       }
     }
     if(n){info[0]=2;return n;}
   }
 }
 // Tie breaks: ver 3 adds an approximate chance of a blank and nearby constraints.
 int idx=-1,naive=-1;
 double best=10,low=10,z=0;
 for(int i:unseen){
   double zero=1;
   int touched=0;
   for(int j:adj[i]){
     if(v[j]==10)zero=0;
     if(v[j]==9)zero*=1-risk[j],touched+=!links[j].empty();
   }
   double cost=risk[i];
   if(ver>=3)cost-=0.022*zero+0.0015*min(4,touched);
   if(cost<best-1e-12)best=cost,idx=i,z=zero;
   if(risk[i]<low-1e-12)low=risk[i],naive=i;
 }
 info[0]=exact?3:4;info[1]=risk[idx];info[2]=low;info[3]=z;info[5]=naive;
 add(idx,0);return n;
}
