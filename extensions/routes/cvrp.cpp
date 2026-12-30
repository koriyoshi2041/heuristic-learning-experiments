// CVRP. Input: n customers, k vehicles, capacity, then depot and n triples (x,y,demand).
// Budget: one candidate per savings edge, insertion position, local move or
// geographic customer score. No optimum or instance identifier passed in.
#include <algorithm>
#include <array>
#include <cmath>
#include <ctime>
#include <iostream>
#include <numeric>
#include <random>
#include <tuple>
#include <vector>
using namespace std;
using R=vector<int>;
using Plan=vector<R>;
int n,k,Q,d[128][128],q[128],scale;
long long budget,used;
mt19937 g;
int rnd(int m){return g()%m;}
struct OutOfBudget{};
inline void charge(){if(used>=budget)throw OutOfBudget{}; ++used;}
int load(const R& r){return accumulate(r.begin(),r.end(),0,[](int s,int a){return s+q[a];});}
int over(int s){return max(0,s-Q);}
int cost(const Plan& p){
    int s=0;
    for(auto &r:p){
        if (r.empty()||load(r)>Q) return 100000000;
        int pre=0;
        for(int a:r){s+=d[pre][a];pre=a;}
        s+=d[pre][0];
    }
    return s;
}
int node(const R& r,int i){return i<0||i>=(int)r.size()?0:r[i];}
int inc(int a,int b,int c){return d[a][b]+d[b][c]-d[a][c];}
void insert(Plan& p,R pool,int pen){
    for(int b:pool){
        int mn=1000000000,ri=-1,at=0;
        for(int i=0;i<k;i++){
            auto &r=p[i];
            int l=load(r), extra=pen*(over(l+q[b])-over(l));
            for(int z=0;z<=(int)r.size();z++){
                charge();
                int delta=inc(node(r,z-1),b,node(r,z))+extra-(r.empty()?10000000:0);
                if(delta<mn){mn=delta;ri=i;at=z;}
            }
        }
        p[ri].insert(p[ri].begin()+at,b);
    }
}
// Parallel Clarke-Wright with randomized generalized savings on later restarts.
Plan savings(bool first){
    Plan p(n+1); R route(n+1);
    for(int i=1;i<=n;++i){route[i]=i;p[i]={i};}
    vector<array<int,3>> edges;
    int lambda=first?100:70+rnd(81),noise=first?0:rnd(26);
    for(int a=1;a<=n;a++)for(int b=a+1;b<=n;b++){
        charge();
        int gain=(100+(noise?rnd(2*noise+1)-noise:0))*(d[0][a]+d[0][b])-lambda*d[a][b];
        edges.push_back({-gain,a,b});
    }
    sort(edges.begin(),edges.end());
    int m=n;
    for(auto [neg,a,b]:edges){
        int i=route[a],j=route[b];
        if(i==j)continue;
        auto &x=p[i],&y=p[j];
        if((x.back()!=a&&x.front()!=a)||(y.back()!=b&&y.front()!=b)||load(x)+load(y)>Q)continue;
        if(x.back()!=a)reverse(x.begin(),x.end());
        if(y.front()!=b)reverse(y.begin(),y.end());
        for(int v:y){x.push_back(v);route[v]=i;}
        y.clear();
        if(--m==k)break;
    }
    // Keep the k heaviest routes. Redistribute the others, then repair overloads.
    stable_sort(p.begin(),p.end(),[](const R& a,const R& b){return load(a)>load(b);});
    R pool;
    for(int i=k;i<m;i++)pool.insert(pool.end(),p[i].begin(),p[i].end());
    p.resize(k);
    sort(pool.begin(),pool.end(),[](int a,int b){return q[a]>q[b];});
    insert(p,pool,1000);
    return p;
}
struct Move{
    int gain=0, kind=0,i=0,j=0,u=0,v=0;
    void test(int delta,int t,int a,int b,int x,int y){
        charge();
        if(delta<gain)*this={delta,t,a,b,x,y};
    }
    void apply(Plan& p){
        auto &a=p[i],&b=p[j];
        if(kind==1)reverse(a.begin()+u,a.begin()+v+1);
        if(kind==2){
            int x=a[u];a.erase(a.begin()+u);
            b.insert(b.begin()+v-(i==j&&v>u),x);
        }
        if(kind==3)swap(a[u],b[v]);
        if(kind==4){
            R tail(a.begin()+u,a.end());a.erase(a.begin()+u,a.end());
            a.insert(a.end(),b.begin()+v,b.end());b.erase(b.begin()+v,b.end());
            b.insert(b.end(),tail.begin(),tail.end());
        }
    }
};
void descend(Plan& p,int pen,bool cache=false){
    Move stored[16][16];
    bool dirty[16]={};fill(dirty,dirty+k,true);
    for(;;){
        Move best;
        for(int i=0;i<k;i++){
            auto &a=p[i];int m=a.size(),s=load(a);
            for(int u=0;u<m;u++)for(int v=u+1;v<m;v++){
                int l=node(a,u-1),r=node(a,v+1);
                best.test(d[l][a[v]]+d[a[u]][r]-d[l][a[u]]-d[a[v]][r],1,i,i,u,v);
            }
            for(int j=0;j<k;j++){
                auto &choice=stored[i][j];
                if(!dirty[i]&&!dirty[j]){
                    if(choice.gain<best.gain)best=choice;
                    continue;
                }
                choice=Move{};
                auto &b=p[j];int h=b.size(),t=load(b);
                auto extra=[&](int g){return pen*(over(s-g)+over(t+g)-over(s)-over(t));};
                int ps=0;
                for(int u=0;u<=m;u++){
                    int x=node(a,u),l=node(a,u-1),r=node(a,u+1);
                    int rem=inc(l,x,r);
                    int pt=0;
                    for(int v=0;v<=h;v++){
                        int y=node(b,v),f=node(b,v-1),e=node(b,v+1);
                        if(u<m && (i==j?(v!=u&&v!=u+1):m>1))
                            choice.test(inc(f,x,y)-rem+(i==j?0:extra(q[x])),2,i,j,u,v);
                        if(j>i){
                            if(u<m&&v<h)choice.test(inc(l,y,r)-rem+inc(f,x,e)-inc(f,y,e)+extra(q[x]-q[y]),3,i,j,u,v);
                            if((u||v<h)&&(v||u<m))
                                choice.test(d[l][y]+d[f][x]-d[l][x]-d[f][y]+extra((s-ps)-(t-pt)),4,i,j,u,v);
                        }
                        pt+=q[y];
                    }
                    ps+=q[x];
                }
                if(choice.gain<best.gain)best=choice;
            }
        }
        if(!best.kind)return;
        if(cache){
            fill(dirty,dirty+k,false);
            dirty[best.i]=dirty[best.j]=true;
        }
        best.apply(p);
    }
}
// Remove a related group near a random customer, then rebuild in mixed order.
Plan shake(Plan p){
    int pivot=1+rnd(n),count=min(n,3+rnd(max(4,n/3)));
    vector<pair<int,int>> rank;
    int noise=rnd(max(1,scale/3));
    for(int a=1;a<=n;a++){charge();rank.emplace_back(d[pivot][a]+rnd(1+noise),a);}
    sort(rank.begin(),rank.end());
    bool removed[128]={};R pool;
    for(int j=0;j<count;j++){int a=rank[j].second;removed[a]=true;pool.push_back(a);}
    for(auto &r:p)r.erase(remove_if(r.begin(),r.end(),[&](int x){return removed[x];}),r.end());
    shuffle(pool.begin(),pool.end(),g);
    insert(p,pool,rnd(2)?1000:1);
    return p;
}
// Simplified adjacent-string removal (Christiaens & Vanden Berghe).
Plan strings(Plan p){
    int pivot=1+rnd(n),count=2+rnd(min(5,k-1));
    vector<array<int,3>> near;
    for(int i=0;i<k;i++){
        int mn=100000000,j0=0;
        for(int j=0;j<(int)p[i].size();j++){
            charge();
            int v=d[pivot][p[i][j]];
            if(v<mn){mn=v;j0=j;}
        }
        near.push_back({mn,i,j0});
    }
    sort(near.begin(),near.end());
    R pool;
    for(int j=0;j<count;j++){
        auto [_,i,x]=near[j];
        auto &r=p[i];int l=1+rnd(min(8,(int)r.size()));
        int a=max(0,x-l+1),b=min(x,(int)r.size()-l);
        int pos=a+rnd(b-a+1);
        pool.insert(pool.end(),r.begin()+pos,r.begin()+pos+l);
        r.erase(r.begin()+pos,r.begin()+pos+l);
    }
    shuffle(pool.begin(),pool.end(),g);
    if(!rnd(3))stable_sort(pool.begin(),pool.end(),[](int a,int b){return q[a]>q[b];});
    insert(p,pool,rnd(2)?1000:1);
    return p;
}
int main(int argc,char** argv){
    int mode=atoi(argv[1]);g.seed(atoi(argv[2]));
    cin>>n>>k>>Q;
    int x[128],y[128];for(int i=0;i<=n;i++)cin>>x[i]>>y[i]>>q[i];
    for(int i=0;i<=n;i++)for(int j=0;j<=n;j++){
        d[i][j]=(int)(hypot(x[i]-x[j],y[i]-y[j])+0.5);
        scale=max(scale,d[i][j]);
    }
    budget=atoll(argv[3])*n*n;
    Plan best;
    int mn=100000000,it=0,legal=0,first=0;
    clock_t t=clock();
    Plan current; int cur=100000000;
    try {
        while(used<budget){
            bool reset=mode<=0||current.empty()||rnd(mode>=4?24:8)==0;
            Plan p=reset?savings(it==0):(mode>=4&&rnd(4)?strings(current):shake(current));
            if(mode>=2&&!reset&&rnd(4)!=0){
                descend(p,1+rnd(4),mode>=3);
            }
            descend(p,1000,mode>=3||mode==-1);
            int z=cost(p);
            ++it;
            if(z>=100000000)continue;
            ++legal;
            if(!first)first=z;
            if(z<mn){mn=z;best=p;}
            if(mode>0){
                if(z<=cur||(!reset && z<cur+scale/5 && !rnd(4))){cur=z;current=p;}
                if(!rnd(12)){current=best;cur=mn;}
            }
        }
    }catch(OutOfBudget&){}
    cout<<mn<<" "<<first<<" "<<it<<" "<<legal<<" "<<used<<" "<<double(clock()-t)/CLOCKS_PER_SEC<<"\n";
    for(auto& r:best){for(int a:r)cout<<a<<" ";cout<<"\n";}
}
