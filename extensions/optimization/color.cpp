#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <set>
#include <vector>
using namespace std;
using V=vector<int>; using Graph=vector<V>;
Graph g;
int n,mode;
long long steps,starts;
clock_t t0,tmax;

mt19937 rng;
int pick(int k){return rng()%k;}
bool expired(){return clock()>=tmax;}
int colors(const V& x){return 1+*max_element(x.begin(),x.end());}
bool legal(const V& x){
    if(int(x.size())!=n)return false;
    for(int i=0;i<n;++i)for(int j:g[i])if(x[i]==x[j])return false;
    return true;
}
V dsatur(){
    ++starts;
    V x(n,-1),sat(n),degree(n),seen(n*n);
    for(int i=0;i<n;i++)degree[i]=g[i].size();
    for(int l=0;l<n;l++){
        int u=-1,t=0,m=-1;
        for(int i=0;i<n;i++)if(x[i]<0){
            int s=sat[i]*n+degree[i];
            if(s>m)m=s,u=i,t=1;
            else if(s==m && !pick(++t))u=i;
        }
        int color=0;while(seen[u*n+color])++color;
        x[u]=color;
        for(int v:g[u])if(x[v]<0){
            degree[v]--;
            if(!seen[v*n+color]++)sat[v]++;
        }
    }
    return x;
}
// Delete the smallest class. Assign uncovered vertices to a minimum-conflict color.
V reduce(V x,int k,bool restart=false){
    int k0=colors(x);V cnt(k0),perm(k0),ids(n);
    for(int c:x)++cnt[c];
    iota(perm.begin(),perm.end(),0);shuffle(perm.begin(),perm.end(),rng);
    sort(perm.begin(),perm.end(),[&](int a,int b){return cnt[a]>cnt[b];});
    V map(k0,-1);for(int i=0;i<k;i++)map[perm[i]]=i;
    for(int& c:x)c=restart?-1:map[c];
    iota(ids.begin(),ids.end(),0);shuffle(ids.begin(),ids.end(),rng);
    for(int u:ids)if(x[u]<0){
        V d(k);
        for(int v:g[u])if(x[v]>=0)d[x[v]]++;
        int b=0,t=1;for(int j=1;j<k;j++)if(d[j]<d[b])b=j,t=1;else if(d[j]==d[b]&&!pick(++t))b=j;
        x[u]=b;
    }
    return x;
}
// Incremental TabuCol: conflict vertices only, aspiration when setting a new best.
int tabu(V& seed,int k,int limit){
    V x=seed,cnt(n*k),forbid(n*k),pos(n,-1),act;
    ++starts;
    int total=0;
    auto update=[&](int i){
        if(cnt[i*k+x[i]]){
            if(pos[i]<0){pos[i]=act.size();act.push_back(i);}
        }else if(pos[i]>=0){
            int last=act.back();act[pos[i]]=last;pos[last]=pos[i];pos[i]=-1;act.pop_back();
        }
    };
    for(int i=0;i<n;i++){
        for(int j:g[i])cnt[i*k+x[j]]++;
        update(i);total+=cnt[i*k+x[i]];
    }
    total/=2; int best=total;
    for(int it=1;it<=limit && total;it++){
        if((it%32==1)&&expired())break;
        int u=-1,to=-1,t=0,dm=n+1;
        for(int i:act){
            int ii=i*k,old=cnt[ii+x[i]];
            for(int c=0;c<k;c++){
                int delta=cnt[ii+c]-old;
                if(delta>dm || c==x[i] || (forbid[ii+c]>=it && total+delta>=best))continue;
                if(delta<dm){dm=delta;u=i;to=c;t=1;}
                else if(!pick(++t)){u=i;to=c;}
            }
        }
        if(u==-1){u=act[pick(act.size())];to=(x[u]+1+pick(k-1))%k;dm=cnt[u*k+to]-cnt[u*k+x[u]];}
        ++steps;
        int was=x[u];
        forbid[u*k+was]=it+1+pick(10)+int(0.6*total);
        x[u]=to;
        for(int j:g[u]){cnt[j*k+was]--;cnt[j*k+to]++;update(j);}
        update(u);total+=dm;
        if(total<best){seed=x;best=total;}
    }
    return best;
}
#include "board.hpp"
#include "partial.hpp"
int main(int argc,char**argv){
    if(argc!=4)return 1;
    mode=atoi(argv[1]);rng.seed(atoi(argv[2]));int ms=atoi(argv[3]);
    int m;cin>>n>>m;g.resize(n);
    for(int i=0,a,b;i<m;i++){cin>>a>>b;g[a].push_back(b);g[b].push_back(a);}
    for(auto&v:g)sort(v.begin(),v.end());
    t0=clock();tmax=t0+ms*(CLOCKS_PER_SEC/1000);
    V best=dsatur();int init=colors(best);
    int lower=2;
    if(mode>=2)lower=max(lower,board(best));
    if(mode==0){
        while(!expired()){V q=dsatur();if(colors(q)<colors(best))best=q;}
    }else{
        int fail=0,leap=1;bool usePartial=false;
        if(mode>=5 && lower==2){
            double avg=2.0*m/n;int hi=0;
            for(auto& a:g)hi=max(hi,int(a.size()));
            // Disproportionately high degrees create long conflict chains.
            usePartial=hi>=1.5*avg;
            if(mode==5 && avg>.35*n && init>=35)leap=max(2,init/14);
        }
        while(!expired()&&colors(best)>lower){
            int k=colors(best)-leap;
            V q=reduce(best,k,fail%2);
            int lim=leap>1?max(300,2*n):max(12000,80*n);
            if(!((mode==4||(usePartial && fail%2==0))?partial(q,k,lim):tabu(q,k,lim))){
                assert(legal(q));best=q;fail=0;
            }else if(leap>1)leap=max(1,leap/2);else ++fail;
        }
    }
    long us=(clock()-t0)*1000000L/CLOCKS_PER_SEC;
    assert(legal(best));
    cout<<init<<" "<<colors(best)<<" "<<steps<<" "<<starts<<" "<<us<<" "<<lower<<'\n';
    for(int c:best)cout<<c<<" ";
    cout<<"\n";
}
