#include "sipp.h"
struct Interaction{int mover,other,t;bool at_goal,cut,late;};
struct Planner {
 const Map &m;
 Sipp &sipp;
 int n,critical=0,late=0,goals=0,starts=0;
 vector<Pair> a;
 vector<vector<int>> h;
 vector<int> len;
 vector<Interaction> hits;
 vector<Path> solved;
 double prep,probe,group_us;vector<int>risk;int count=0;
 Planner(const Map&m,Sipp&sipp,vector<Pair>a):m(m),sipp(sipp),n(a.size()),a(a){
    auto begin=Clock::now();
    for(auto [s,g]:a){
        h.push_back(m.dist(g));len.push_back(h.back()[s]);
        if(len.back()>=INF)throw runtime_error("unconnected task");
    }
    prep=us(begin);begin=Clock::now();
    vector<int>start(m.n,-1),goal(m.n,-1);
    for(int i=0;i<n;i++){start[a[i].s]=i;goal[a[i].g]=i;}
    for(int i=0;i<n;i++){
        auto p=m.route(a[i].s,h[i]);
        for(int t=0;t<int(p.size());t++){
            int v=p[t],j=goal[v],k=start[v];
            if(j>=0&&i!=j){
                bool cut=m.blocks(v,a[i].s,a[i].g),urgent=t>=len[j];
                goals++;late+=urgent;critical+=cut&&urgent;
                hits.push_back({i,j,t,true,cut,urgent});
            }
            if(k>=0&&i!=k){
                starts++;
                hits.push_back({i,k,t,false,m.blocks(v,a[i].s,a[i].g),false});
            }
        }
    }
    probe=us(begin);begin=Clock::now();
    // Charge risk methods for building their own map of occupied goals.
    fill(goal.begin(),goal.end(),-1);
    for(int i=0;i<n;i++)goal[a[i].g]=i;
    // If every other agent were parked, would I have any remaining route?
    vector<int>color(m.n,-1);vector<int>q(m.n);
    for(auto v:m.cells)if(goal[v]<0&&color[v]<0){
        int end=1;q[0]=v;color[v]=v;
        for(int j=0;j<end;j++)for(int u:m.nb[q[j]])if(color[u]<0&&goal[u]<0){
            color[u]=v;q[end++]=u;
        }
    }
    for(auto [s,g]:a){
        bool ok=s==g;
        for(int y:m.nb[g])if(s==y||color[y]!=-1&&color[s]==color[y])ok=true;
        risk.push_back(!ok);
        count+=!ok;
    }
    group_us=us(begin);
 }
 vector<int> order(const string&rule,mt19937 &rng,int attempt){
    vector<int> z(n); iota(z.begin(),z.end(),0);
    if(rule=="volume"||rule=="longtail"){
        stable_sort(z.begin(),z.end(),[&](int i,int j){return len[i]>len[j];});
        if(rule=="volume")stable_sort(z.begin()+count,z.end(),[&](int i,int j){return len[i]<len[j];});
        else stable_sort(z.begin(),z.end(),[&](int i,int j){return risk[i]>risk[j];});
        return z;
    }
    if(rule=="permute"){
        auto shuffled=risk;
        shuffle(shuffled.begin(),shuffled.end(),rng);
        stable_sort(z.begin(),z.end(),[&](int i,int j){
            if(shuffled[i]!=shuffled[j])return shuffled[i]>shuffled[j];
            return shuffled[i]?len[i]>len[j]:len[i]<len[j];
        });
        return z;
    }
    if(rule=="risk"||rule=="allwalls"||rule=="strong"){
        stable_sort(z.begin(),z.end(),[&](int i,int j){
            if(rule=="allwalls"&&count>0)return len[i]>len[j];
            if(rule=="strong"&&count*5>=n)return len[i]>len[j];
            if(risk[i]!=risk[j])return risk[i]>risk[j];
            return risk[i]?len[i]>len[j]:len[i]<len[j];
        });
        return z;
    }
    if(attempt||rule=="random")shuffle(z.begin(),z.end(),rng);
    else stable_sort(z.begin(),z.end(),[&](int i,int j){return (rule=="short"||rule=="s_cut"||rule=="s_late"||rule=="s_sp")?len[i]<len[j]:len[i]>len[j];});
    if(rule=="long"||rule=="short"||rule=="random")return z;
    vector<vector<int>> after(n); vector<int>deg(n);
    for(auto [i,j,t,isgoal,cut,urgent]:hits){
        bool take=(rule=="sp"||rule=="s_sp")||((rule=="cut"||rule=="s_cut")&&isgoal&&cut&&urgent)||((rule=="late"||rule=="s_late")&&isgoal&&urgent);
        if(take){
            if(!isgoal)swap(i,j);
            after[i].push_back(j);deg[j]++;
        }
    }
    vector<int> result;result.reserve(n);
    for(int k=0;k<n;k++){
        int pick=-1;
        for(int j:z)if(deg[j]>=0&&(pick==-1||deg[j]<deg[pick])){
            pick=j;if(!deg[j])break;
        }
        result.push_back(pick);
        deg[pick]=-1;
        for(int j:after[pick])if(deg[j]>0)deg[j]--;
    }
    return result;
 }
 void run(string method,int seed,int retries,int limit,ostream&out,ostream&traces){
    auto t0=Clock::now(); mt19937 rng(seed);
    int attempts=0,plans=0,exp=0,cost=0,mk=0,fail=-1,firstDone=0,firstExp=0;
    double firstUs=0;
    vector<int>z;
    solved.clear();solved.resize(n);
    bool ok=false;
    vector<int> alts[2];int fails[2]={-1,-1};
    for(int k=0;k<retries&&exp<limit;k++){
        if(method=="LS"||method=="SL"){
            int j=k%2;
            if(k<2)z=order((method=="LS")^bool(j)?"long":"short",rng,0);
            else {z=alts[j];rotate(z.begin(),find(z.begin(),z.end(),fails[j]),find(z.begin(),z.end(),fails[j])+1);}
            alts[j]=z;
        }else if(k&&method!="long"&&method!="random"&&method!="short"){
            auto i=find(z.begin(),z.end(),fail);rotate(z.begin(),i,i+1);
        }else z=order(method=="repair"?"long":(method=="s_repair"?"short":method),rng,k);
        sipp.reset(limit-exp);attempts++;cost=mk=0;fail=-1;
        for(int i:z){
            Path p=sipp.plan(a[i].s,a[i].g,h[i]);
            if(p.empty()){fail=i;break;}
            cost+=p.size()-1;mk=max(mk,(int)p.size()-1);
            sipp.reserve(p);
            solved[i]=std::move(p);
        }
        exp+=sipp.expanded;plans+=sipp.planned;fails[k%2]=fail;
        if(k==0){firstUs=us(t0);firstDone=fail<0;firstExp=exp;}
        if(fail<0){ok=true;break;}
    }
    sipp.reset(0); double elapsed=us(t0);
    out<<method<<','<<goals<<','<<starts<<','<<late<<','<<critical<<','<<firstDone<<','<<firstExp<<','<<firstUs<<','<<ok<<','<<attempts<<','<<exp<<','<<plans<<','<<(ok?cost:0)<<','<<(ok?mk:0)<<','<<elapsed<<','<<prep<<','<<probe<<','<<count<<','<<group_us<<'\n';
    if(ok){traces<<method<<' '<<n<<' '<<cost<<' '<<mk<<"\n";for(auto &p:solved)write_path(traces,p);}
 }
};
int main(int argc,char**argv){
    if(argc<4)return 2;
    int tries=stoi(argv[1]),limit=stoi(argv[2]);
    ofstream tr(argv[3]);
    cout<<"map,scen,id,n,index_us,method,goals,starts,late,critical,first,first_exp,first_us,win,attempts,expanded,plans,cost,makespan,search_us,prep_us,probe_us,risk,group_us\n";
    Map m;
    while(m.load()){
        auto t0=Clock::now();m.index();double idx=us(t0);
        Sipp s(m);
        for(int i=0;i<m.trials;i++){
            string kind;int id,n;
            cin>>kind>>id>>n;vector<Pair>a(n);
            for(auto &e:a)cin>>e.s>>e.g;
            tr<<"@ "<<m.name<<" "<<kind<<" "<<id<<" "<<n<<"\n";
            Planner trial(m,s,a);
            vector<string> methods={"repair","s_repair","risk","allwalls","volume","longtail","LS","SL","sp"};
            mt19937 swapper(31337+id*12345+n);shuffle(methods.begin(),methods.end(),swapper);
            for(auto &method:methods){
                cout<<m.name<<','<<kind<<','<<id<<','<<n<<','<<idx<<',';
                trial.run(method,371+(kind=="random"?11:43)*n+id*257,tries,limit,cout,tr);
            }
        }
    }
}
