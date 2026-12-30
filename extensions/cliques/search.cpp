#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
using namespace std;
using V=vector<int>;
using W=uint64_t;
constexpr int Max=1536,B=Max/64;
int n,m,b,mode,steps,runs;
W edge[Max][B],allowed[B],zero[B],one[B];
int d[Max],pen[Max],ban[Max];
clock_t base,deadline;
mt19937 gen;
V best,ranked,q;
int pick(int k){return gen()%k;}
bool has(int i,int j){return edge[i][j>>6]>>(j&63)&1;}
bool endtime(){return clock()>=deadline;}
void save(){if(q.size()>best.size())best=q;}
void push(int u){q.push_back(u);steps++;save();}
void reset(int lim,int sign){
    q.clear();runs++;
    fill(allowed,allowed+b,0);
    for(int j=0;j<lim;j++){
        int u=ranked[sign>0?n-1-j:j];
        allowed[u>>6]|=1ull<<(u&63);
    }
}
template<class F> void each(W* set,F fn){
    for(int j=0;j<b;j++){
        W a=set[j];
        while(a){int u=j*64+__builtin_ctzll(a);a&=a-1;fn(u);}
    }
}
// Restricted candidate list over degrees in the residual subgraph.
void grasp(){
    while(!endtime()){
        reset(n,0);
        int width=(runs-1)%4+1;
        push(pick(n));
        for(;;){
            int last=q.back();for(int j=0;j<b;j++)allowed[j]&=edge[last][j];
            int top[4]={-1,-1,-1,-1},score[4]={-1,-1,-1,-1},k=0;
            each(allowed,[&](int u){
                int z=0;for(int j=0;j<b;j++)z+=__builtin_popcountll(allowed[j]&edge[u][j]);
                int s=z*1024+pick(1024);int l=width-1;
                if(s>score[l]){
                    for(;l>0&&score[l-1]<s;l--){score[l]=score[l-1];top[l]=top[l-1];}
                    score[l]=s;top[l]=u;
                }
                k++;
            });
            if(!k)break;
            push(top[pick(min(k,width))]);
        }
    }
}
// Excluding current members, C0 fits immediately, C1 fits after ejecting one blocker.
bool candidates(){
    for(int j=0;j<b;j++){zero[j]=allowed[j];one[j]=0;}
    for(int u:q){
        for(int j=0;j<b;j++){
            W e=edge[u][j];one[j]=(one[j]&e)|(zero[j]&~e);zero[j]&=e;
        }
    }
    for(int u:q)one[u>>6]&=~(1ull<<(u&63));
    for(int j=0;j<b;j++)if(zero[j])return true;
    return false;
}
void local(int lim,int sign,int pd){
    reset(lim,sign);
    int stale=0;
    while(stale<50){
        bool easy=candidates();
        int u=-1,s=1000000,t=0;
        each(easy?zero:one,[&](int v){
            if(!easy && ban[v]>steps)return;
            if(pen[v]<s)s=pen[v],t=1,u=v;
            else if(pen[v]==s&&!pick(++t))u=v;
        });
        if(u<0)break;
        if(!easy){
            int i=0;while(i<int(q.size())&&has(u,q[i]))i++;
            assert(i<int(q.size()));int old=q[i];q[i]=q.back();q.pop_back();
            ban[old]=steps+5+pick(10);stale++;
        }else stale=0;
        push(u);
    }
    for(int v:q)pen[v]++;
    if(runs%pd==0)for(int i=0;i<n;i++)if(pen[i])pen[i]--;
}
#include "band.hpp"
#include "probe.hpp"
int main(int argc,char **argv){
    if(argc!=4)return 1;
    mode=atoi(argv[1]);gen.seed(atoi(argv[2]));int ms=atoi(argv[3]);
    cin>>n>>m;assert(n<=Max);b=(n+63)/64;
    V p(n);iota(p.begin(),p.end(),0);shuffle(p.begin(),p.end(),gen);
    int count=0;
    for(int i=0;i<n;i++){
        for(int j=0;j<=i/8;j++){
            int z=cin.get(); // binary rows follow the two decimal integers and a newline
            if(!i){assert(z=='\n');z=cin.get();}
            assert(z>=0);
            while(z){
                int k=8*j+7-__builtin_ctz(z);z&=z-1;assert(k<i);
                int u=p[i],v=p[k];edge[u][v/64]|=1ull<<(v%64);edge[v][u/64]|=1ull<<(u%64);
                d[u]++;d[v]++;count++;
            }
        }
    }
    assert(count==m);
    base=clock();deadline=base+ms*(CLOCKS_PER_SEC/1000);
    ranked.resize(n);iota(ranked.begin(),ranked.end(),0);
    sort(ranked.begin(),ranked.end(),[](int i,int j){return d[i]<d[j];});
    Signal signal;long diagnostic=0;int initial=0;bool runSpec=false;
    if(mode>=3){
        clock_t stop=deadline;
        deadline=base+(stop-base)/8;
        grasp();deadline=stop;
        double p=2.0*m/n/(n-1),var=0;
        for(int i=0;i<n;i++)var+=pow(d[i]-(n-1)*p,2)/n;
        initial=best.size();
        bool eligible=n>=64 && n<=850 && p<.85 && var<1.6*n*p*(1-p);
        runSpec=(mode==3||mode==5)&&eligible;
        if(mode>=6 && eligible){
            auto start=clock(); signal=probe(initial,mode>=8?(mode==8?18:mode==9?38:mode==12?80:56):18);
            runSpec=mode<8 && decide(signal,initial);
            diagnostic=(clock()-start)*1000000L/CLOCKS_PER_SEC;
            if(mode>=7 && signal.clique>best.size())best=signal.witness;
        }
        if(runSpec){
            if(mode==5)deadline=base+(stop-base)*3/8;
            auto t=clock();
            bands(best.size());
            spectral_us=(clock()-t)*1000000L/CLOCKS_PER_SEC;deadline=stop;
        }
    }
    if(mode==0)grasp();
    else while(!endtime()){
        if(mode==1||mode>=3)local(n,0,10);
        else{
            int j=runs%10;
            if(j<5)local(n,0,10);
            else if(j<9)local(n*(j-3)/10,-1,5);
            else local(n/2,1,2);
        }
    }
    long us=(clock()-base)*1000000L/CLOCKS_PER_SEC;
    for(int i:best)for(int j:best)if(i!=j)assert(has(i,j));
    cout<<best.size()<<" "<<steps<<" "<<runs<<" "<<us<<" "<<spectral_best<<" "<<spectral_us<<" "<<initial<<" "<<runSpec<<" "<<diagnostic<<" "<<signal.clique<<" "<<signal.dense<<" "<<signal.spread<<" "<<signal.peak<<'\n';
    V inv(n);for(int i=0;i<n;i++)inv[p[i]]=i;
    for(int i:best)cout<<inv[i]+1<<" ";
    cout<<'\n';
}
