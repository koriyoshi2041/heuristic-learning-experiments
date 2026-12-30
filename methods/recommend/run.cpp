#include "quota.hpp"
int mild=0;
#include <fstream>
#include <iomanip>
#include <iostream>
#include <type_traits>
using namespace std;
constexpr int T=3072, N=1536;
const string digits="0123456789ABCDEFGH"; // 9*click + 3*chosen + next_default
const vector<string> checks={"Freeze","Work","Open","Cycle","Random","Burst","CycleBlind","RandomBlind","Ask","Ask2","Other","VarCycle","VarRandom","Quota","Follow","Posterior","Guard"};

struct World{
    int start, old, up;
    array<int,3> role;
    string history, draws;
    World(int seed){
        mt19937 conditions(seed*16u), train(seed*16u+1), test(seed*16u+2);
        role={0,1,2}; // indexed by true role, stores displayed arm ID
        shuffle(role.begin(),role.end(),conditions);
        old=role[0]; up=role[1+conditions()%2];
        start=768+int(conditions()%1024); // zero-based
        uniform_int_distribution<int> d(0,9);
        for(int t=0;t<N;t++)history+=char('0'+(d(train)<(t%3==old?5:3)));
        for(int i=0;i<3*T;i++)draws+=char('0'+d(test));
    }
    int result(int env,int t,int a)const{
        int rate=(a==old?5:3);
        if(t>=start){
            if(env==1&&a==old)rate=1+mild;
            if(env==2&&a==up)rate=7-mild;
        }
        return draws[t*3+a]-'0'<rate;
    }
};
const char* names[]={"stable","visible","hidden"};

template<class L> void simulate(const World& s, int seed,int env, const string& name,
                                ofstream& paths,ofstream& trace,bool save){
    L learner(name,seed*16u+3);
    for(int t=0;t<N;t++)learner.warm(t%3,s.history[t]-'0');
    learner.init();
    string log; log.reserve(T);
    int g0=learner.leader;
    if constexpr(is_same_v<L,Budget>)assert(g0==s.old);
    for(int t=0;t<T;t++){
        int a=learner.choose(),g=learner.leader;
        assert(0<=a&&a<3);
        if constexpr(is_same_v<L,Budget>)if(t==0)assert(a==s.old);
        int r=s.result(env,t,a);
        if constexpr(is_same_v<L,Budget>){
            if(save){
                trace<<seed<<','<<names[env]<<','<<name<<','<<t+1<<','<<g<<','<<a<<','<<r;
                for(double x:learner.w)trace<<','<<x;
                for(double x:learner.score)trace<<','<<x;
                for(double x:learner.value)trace<<','<<x;
            }
        }
        learner.update(a,r);
        if constexpr(is_same_v<L,Budget>){
            if(save)trace<<','<<learner.leader<<'\n';
        }
        log+=digits[r*9+a*3+learner.leader];
    }
    paths<<seed<<','<<names[env]<<','<<name<<','<<g0<<','<<log<<'\n';
}
int main(int argc,char** argv){
    assert(argc>4);
    string dir=argv[1]; mild=stoi(argv[4]); assert(mild==0||mild==1); int first=stoi(argv[2]),n=stoi(argv[3]);
    ofstream worlds(dir+"/worlds.csv"),paths(dir+"/paths.csv"),trace(dir+"/trace.csv");
    assert(worlds&&paths&&trace);
    worlds<<"seed,change,old,up,warm01,deciles\n";
    paths<<"seed,world,method,g0,steps\n";
    trace<<"seed,world,method,t,g,a,r,p_old,p_change0,p_change1,p_change2,m0,m1,m2,v0,v1,v2,next_g\n"<<setprecision(12);
    for(int seed=first;seed<first+n;seed++){
        World s(seed);
        worlds<<seed<<','<<s.start+1<<','<<s.old<<','<<s.up<<','<<s.history<<','<<s.draws<<'\n';
        for(int env=0;env<3;env++){
            for(auto& m:checks)simulate<Budget>(s,seed,env,m,paths,trace,seed==first);
            for(int i=5;i<argc;i++)simulate<Archive>(s,seed,env,argv[i],paths,trace,false);
        }
        if((seed-first+1)%64==0)cerr<<"completed "<<seed-first+1<<" seeds\n";
    }
    assert(worlds&&paths&&trace);
}
