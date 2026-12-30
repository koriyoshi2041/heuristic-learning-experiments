// Follow-up with the original decision rule reused verbatim except for the
// choice of which observation to request when the rule would intervene.
#include "learner.hpp"
struct Explore: Check {
    string name;
    static string parent(const string& m){
        if(m=="VarRandom")return "Random";
        if(m=="VarCycle")return "Cycle";
        if(m=="Ask" || m=="Other" || m=="Ask2")return "Open";
        return m;
    }
    Explore(const string& m,unsigned seed):Check(parent(m),seed),name(m){}
    int choose(){
        int a=Check::choose();
        if(name==method || a==leader)return a;
        if(name=="Ask2"&&value[a]<=.002)return leader;
        Triple variance{};
        for(int j=0;j<3;j++){
            double p=w[j+1], change=rates[j+1][j]-rates[0][j];
            variance[j]=p*(1-p)*change*change;
        }
        if(name=="Other"||fixed)variance[leader]=-1;
        return best(variance);
    }
};
