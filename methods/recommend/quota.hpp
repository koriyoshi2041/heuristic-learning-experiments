#include "check.hpp"
struct Budget: Explore {
    string variant;
    int initial=-1, lasthit=-1;
    bool guard_changed=false, last_probe=false;
    static string baseline(string m){
        if(m=="Quota"||m=="Follow")return "VarCycle";
        if(m=="Guard"||m=="Posterior")return "Work";
        return m;
    }
    Budget(string m,unsigned seed):Explore(baseline(m),seed),variant(m){}
    void init(){Explore::init();initial=leader;}
    int choose(){
        if(variant=="Posterior"){
            if(!t)return leader;
            double x=generate_canonical<double,32>(timing);
            int h=0;
            while(h<3 && (x-=w[h])>0)h++;
            return best(rates[h]);
        }
        if(variant!="Quota"&&variant!="Follow")return Explore::choose();
        int k=t%192;
        if(!k){assert(!t||spent==8); spent=0;}
        Triple var;
        for(int j=0;j<3;j++){
            double p=w[1+j],delta=rates[j+1][j]-rates[0][j];
            var[j]=p*(1-p)*delta*delta;
        }
        bool can_interrupt=best(var)!=leader;
        bool trigger=(variant=="Quota")?
            (value[best(value)]>.002):(last_probe&&lasthit==best(var));
        bool due=k+1>=24*(spent+1);
        if(spent<8 && (due||(can_interrupt&&trigger))){
            ++spent;
            var[leader]=-1;
            return best(var);
        }
        return leader;
    }
    void update(int a,int r){
        last_probe=a!=leader;
        lasthit=r?a:-1;
        int before=leader;
        Explore::update(a,r);
        if(variant=="Guard"){
            if(guard_changed)leader=before;
            else if(w[initial+1]>=.99){
                auto alternative=score;
                alternative[initial]=-1;
                leader=best(alternative);
                guard_changed=true;
            } else leader=initial;
        }
    }
};
