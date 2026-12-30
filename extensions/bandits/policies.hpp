#include <vector>
#include <algorithm>
#include <string>
#include <cmath>
#include <random>
#include <deque>
using namespace std;
struct Policy{
 mt19937 rng;
 int k,t=0,resets=0;
 string type;
 vector<double> win,lose;
 vector<int> last;
 int stale=0,pause=0,period=0,cap=0,credit=0;
 vector<vector<int>> cum;
 deque<pair<int,int>> queue;
 double gamma=1;
 int window=0;
 Policy(int seed,int arms,string method):rng(seed),k(arms),type(method),win(k),lose(k),last(k),cum(k,vector<int>(1)){
   if(type[0]=='H'||type[0]=='D')gamma=1.-1./stoi(type.substr(1));
   if(type[0]=='S')cap=stoi(type.substr(1));
   if(type[0]=='A')credit=stoi(type.substr(1)),cap=160;
   if(type[0]=='F')period=stoi(type.substr(1));
   if(type[0]=='P')pause=stoi(type.substr(1));
   if(type[0]=='R')stale=stoi(type.substr(1));
   if(type[0]=='W')window=stoi(type.substr(1));
 }
 int choose(){
   if(cap){
     // A brief retest, not just one pull. Reduce the old sample count
     // before re-entering an arm that has been dormant.
     // When the incumbent is successful, interrupt less. For sparse rewards
     // keep enough observations to represent several successes.
     double p=0.;
     if(credit)for(int i=0;i<k;i++)if(win[i]+lose[i]>=25)
       p=max(p,(win[i]+1)/(win[i]+lose[i]+2));
     double delay=credit?cap*max(1.,p/(1.-p)):cap;
     double count=credit?max(8.,credit/max(.01,p)):8.;
     for(int i=0;i<k;i++)if(t-last[i]>=delay){
       double f=min(1.,count/(win[i]+lose[i]+1));
       win[i]*=f;lose[i]*=f;last[i]=t;
     }
   }
   if(period){
     int i=min_element(last.begin(),last.end())-last.begin();
     if(t-last[i]>=period)return i;
   }
   int a=0;double best=-1;
   for(int i=0;i<k;i++){
     double f=1.;
     if(stale){
       double age=double(t-last[i])/stale;
       f=1./(1.+age*age);
     }
     double x=gamma_distribution<double>(win[i]*f+1)(rng),y=gamma_distribution<double>(lose[i]*f+1)(rng);
     double p=x/(x+y);
     if(p>best)best=p,a=i;
   }
   return a;
 }
 static double evidence(int s,int n){
   if(s==0||s==n)return 0;
   return s*log(double(s)/n)+(n-s)*log(double(n-s)/n);
 }
 void update(int a,int r){
   ++t;
   if(type[0]=='C'){
     int delay=stoi(type.substr(1));
     double f=exp(-double(t-last[a]-1)/delay);
     win[a]*=f;lose[a]*=f;
   }
   if(pause){
     for(int i=0;i<k;i++)if(t-last[i]>=pause){
       // Carry the correction through future pulls. Preserve the full,
       // unweighted sequence separately for change-point detection.
       double f=1.-1./pause;win[i]*=f;lose[i]*=f;
     }
   }
   last[a]=t;
   if(gamma<1)for(int i=0;i<k;i++)win[i]*=gamma,lose[i]*=gamma;
   win[a]+=r;lose[a]+=1-r;
   if(window){
     queue.push_back({a,r});
     if(queue.size()>window){
       auto [i,b]=queue.front();queue.pop_front();
       win[i]-=b;lose[i]-=1-b;
     }
   }
   if(type=="Local"||type=="Global"||cap||period||stale||pause||type[0]=='H'||type[0]=='C'){
     auto& u=cum[a];u.push_back(u.back()+r);
     int n=u.size()-1;
     if(n%4||n<16)return;
     double pooled=evidence(u[n],n);
     for(int w=8;w*2<=n;w*=2){
       int s=u[n]-u[n-w];
       if(evidence(s,w)+evidence(u[n-w],n-w)-pooled<6.5)continue;
       resets++;
       if(type=="Global")for(int i=0;i<k;i++)if(i!=a)win[i]=lose[i]=0,cum[i]={0};
       u.erase(u.begin(),u.end()-w-1);int offset=u[0];for(int& b:u)b-=offset;
       win[a]=s;lose[a]=w-s;break;
     }
   }
 }
};
