#include "sipp/sipp.h"
#include "joint.h"
// Controlled intervention. No part of this file is used by the original MAPF solver.
int main(int argc,char**argv){
    Map m;ofstream tr(argv[1]);mt19937 rng(560302);
    cout<<"map,file,row,s,g,p,onroute,cut,base,detour,index_us,lookup_us,method,win,attempts,plans,nodes,cost,move,search_us,prep_us\n";
    while(m.load()){
        auto now=Clock::now();m.index();double idx=us(now);Sipp solver(m);
        for(int a=0;a<m.trials;a++){
            string kind;int file,n;cin>>kind>>file>>n;int kept=0;
            for(int row=1;row<=n;row++){
                int s,g;cin>>s>>g;if(kept==20)continue;
                now=Clock::now();auto h=m.dist(g);double prep=us(now);
                if(h[s]<4||h[s]==INF)continue;
                kept++;
                auto line=m.route(s,h);vector<int> off;vector<bool> on(m.n);
                for(int x:line)on[x]=true;
                for(int x:m.cells)if(!on[x])off.push_back(x);
                for(int p:{line[uniform_int_distribution<int>(1,line.size()-2)(rng)],off.at(uniform_int_distribution<int>(0,off.size()-1)(rng))}){
                    now=Clock::now();bool cut=m.blocks(p,s,g);double dt=us(now);
                    // Use the independent reference distance only for evaluation.
                    int detour=m.dist(g,p)[s];if(cut!=(detour==INF))throw runtime_error("bad cut");
                    tr<<"@ "<<m.name<<' '<<file<<' '<<row<<' '<<s<<' '<<g<<' '<<p<<'\n';
                    vector<string> rules{"retry","yield","gate","path"};
                    shuffle(rules.begin(),rules.end(),rng);
                    for(auto&rule:rules){
                        int tries=0,calls=0,expanded=0;
                        Path mobile,park; bool ok=false;
                        now=Clock::now();
                        bool let=rule=="yield"||(rule=="gate"&&cut);
                        if(rule=="path"){auto r=m.route(s,h);let=find(r.begin(),r.end(),p)!=r.end();}
                        for(int j=0;j<2&&expanded<240000;j++){
                            tries++; solver.reset(240000-expanded);
                            park={p};
                            if(!let)solver.reserve(park);
                            mobile=solver.plan(s,g,h);
                            if(let&&find(mobile.begin(),mobile.end(),p)!=mobile.end()){
                                solver.reserve(mobile);
                                park=solver.plan(p,p,m.dist(p));
                            }
                            calls+=solver.planned;expanded+=solver.expanded;
                            if(!mobile.empty()&&!park.empty()){ok=true;break;}
                            let=!let;
                            if(rule=="gate")break; // either stationary is impossible or it suffices
                        }
                        if(!ok&&expanded<240000){
                            auto j=joint(m,s,g,p,h,240000-expanded);
                            tries++;calls++;expanded+=j.expanded;
                            mobile=j.mobile;park=j.park;ok=!mobile.empty();
                        }
                        solver.reset(0); double elapsed=us(now);
                        int cost=ok?mobile.size()+park.size()-2:0;
                        cout<<m.name<<','<<file<<','<<row<<','<<s<<','<<g<<','<<p<<','<<on[p]<<','<<cut<<','<<h[s]<<','<<(detour==INF?-1:detour)<<','<<idx<<','<<dt<<','<<rule<<','<<ok<<','<<tries<<','<<calls<<','<<expanded<<','<<cost<<','<<(ok&&park.size()>1)<<','<<elapsed<<','<<prep<<'\n';
                        if(ok){tr<<rule<<"\n";write_path(tr,mobile);write_path(tr,park);}
                    }
                }
            }
            if(kept!=20)throw runtime_error("insufficient rows "+m.name);
        }
    }
}
