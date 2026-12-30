// Exact two-agent fallback for the controlled intervention.
// State is positions after a synchronous move. No external reservations.
#include <unordered_map>
struct JointResult{Path mobile,park;int expanded;};
JointResult joint(const Map&m,int s,int g,int p,const vector<int>&h,int lim){
    auto d=m.dist(p);
    struct J{int a,b,t,back;};
    vector<J>pool;
    using Key=array<int,3>;
    priority_queue<Key,vector<Key>,greater<Key>>q;
    unordered_map<long long,int> best;
    auto push=[&](int a,int b,int t,int prev){
        long long k=1LL*m.n*a+b;
        auto z=best.find(k);if(z!=best.end()&&z->second<=t)return;
        best[k]=t;
        int lb=max(h[a],d[b]);
        q.push({t+lb,lb,(int)pool.size()});pool.push_back({a,b,t,prev});
    };
    push(s,p,0,-1);
    JointResult r{{},{},0};
    while(!q.empty()&&r.expanded<lim){
        auto [f,lb,i]=q.top();q.pop();
        auto [a,b,t,prev]=pool[i];
        if(t>best.at(1LL*m.n*a+b))continue;
        r.expanded++;
        if(a==g&&b==p){
            for(int j=i;j!=-1;j=pool[j].back){
                r.mobile.push_back(pool[j].a);r.park.push_back(pool[j].b);
            }
            for(auto x:{&r.mobile,&r.park}){
                reverse(x->begin(),x->end());
                while(x->size()>1&&x->back()==x->at(x->size()-2))x->pop_back();
            }
            return r;
        }
        auto u=m.nb[a],v=m.nb[b];u.push_back(a);v.push_back(b);
        for(int x:u)for(int y:v)
            if(x!=y&&!(x==b&&y==a))push(x,y,t+1,i);
    }
    return r;
}
