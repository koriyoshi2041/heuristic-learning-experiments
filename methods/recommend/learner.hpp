// Information boundary: neither latent rates, break time, evaluation horizon,
// nor counterfactual outcomes are arguments of any learner.
#pragma once
#include <array>
#include <numeric>
#include <cassert>
#include <vector>
#include "policies.hpp"
using Triple = array<double,3>;
int best(const Triple &p){return int(max_element(p.begin(),p.end())-p.begin());}

struct Check {
    string method;
    mt19937 timing, targeting;
    array<bool,192> slots{};
    int trained=0, t=0, spent=0, leader=-1;
    Triple success{}, rates[4]{}, score{}, value{};
    array<double,4> w{1.,0.,0.,0.}; // 0 old, 1+i change in arm i
    bool fixed, blind;
    Check(const string &m,unsigned seed):method(m), timing(seed),targeting(seed+1),
        fixed(m=="Cycle"||m=="Random"||m=="Burst"||m=="CycleBlind"||m=="RandomBlind"),
        blind(m=="CycleBlind"||m=="RandomBlind") {
        assert(fixed||m=="Open"||m=="Work"||m=="Freeze");
    }
    void warm(int i,int r) {success[i]+=r; ++trained;}
    void init(){
        for(int i=0;i<3;i++)rates[0][i]=(success[i]+1)/(trained/3+2.);
        int old=best(rates[0]);
        for(int i=0;i<3;i++){
            rates[1+i]=rates[0];
            rates[1+i][i]=clamp(rates[0][i]+(i==old?-.4:.4),.02,.98);
        }
        predict();
    }
    void predict(){
        if(method=="Freeze"){score=rates[0];leader=best(score);return;}
        double mass=w[0]/4096.;
        w[0]-=mass;
        for(int j=1;j<4;j++)w[j]+=mass/3.;
        score.fill(0);
        for(int j=0;j<4;j++)for(int i=0;i<3;i++)score[i]+=w[j]*rates[j][i];
        leader=best(score);
        value.fill(0);
        for(int j=0;j<4;j++)for(int i=0;i<3;i++)
            value[i]+=w[j]*max(0.,rates[j][i]-rates[j][leader]);
    }
    int choose(){
        if(method=="Freeze"||method=="Work")return leader;
        int c=(leader+1)%3, other=(leader+2)%3;
        if(value[other]>value[c])swap(c,other);
        if(method=="Open")return value[c]>.0008?c:leader;
        int k=t%192;
        if(!k){
            assert(!t||spent==8);
            spent=0;
            // Same calendar in the two random variants, separate target seed.
            if(method=="Random"||method=="RandomBlind"){
                slots.fill(false);
                for(int n=0;n<8;){
                    int slot=uniform_int_distribution<int>(1,191)(timing);
                    if(!slots[slot])slots[slot]=true,n++;
                }
            }
        }
        bool due=(k+1)>=24*(spent+1);
        if(method=="Random"||method=="RandomBlind")due=slots[k];
        if(method=="Burst"&&value[c]>.002)due=true;
        if(spent<8&&due){
            ++spent;
            return blind?(leader+1+int(targeting()%2))%3:c;
        }
        return leader;
    }
    void update(int i,int r){
        ++t;
        if(method=="Freeze")return;
        double sum=0;
        for(int j=0;j<4;j++){
            w[j]*=r?rates[j][i]:1.-rates[j][i];
            sum+=w[j];
        }
        assert(sum>0);
        for(double &p:w)p/=sum;
        predict();
    }
};

struct Archive {
    Policy p;
    int leader;
    Archive(const string &m,unsigned seed):p(seed,3,m){}
    void warm(int i,int r){p.update(i,r);}
    void init(){
        Triple s;
        for(int i=0;i<3;i++)s[i]=(p.win[i]+1.)/(p.win[i]+p.lose[i]+2.);
        leader=best(s);
    }
    int choose(){return p.choose();}
    void update(int i,int r){p.update(i,r);init();}
};
