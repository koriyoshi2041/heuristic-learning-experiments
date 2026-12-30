#include <algorithm>
#include <cmath>
#include <iostream>
#include <ctime>
#include <string>
#include <random>
#include <vector>
#include <array>
using namespace std;
using Row=vector<int>;
using Sol=vector<Row>;
int cap,lower;
mt19937 gen;
double endtime;
bool intime(){return clock()<endtime;}
Sol bfd(Row a){
 sort(a.rbegin(),a.rend());Sol b;Row r;
 for(int x:a){
   int j=b.size(),w=cap+1;
   for(int k=0;k<(int)b.size();k++)if(r[k]>=x && r[k]<w)w=r[k],j=k;
   if(j==(int)b.size())b.push_back({}),r.push_back(cap);
   r[j]-=x;b[j].push_back(x);
 }
 return b;
}
// Anchor a large object, then look at all one- and two-item completions
// by a sorted two-pointer scan. Resolve equal fits with reservoir sampling.
Sol fillbin(Row a,int attempt){
 sort(a.begin(),a.end());Sol b;
 while(a.size()){
   int anchor=a.size()-1;
   if(attempt%3 && gen()%3==0)anchor-=gen()%min(6,(int)a.size());
   int x=a[anchor];a.erase(a.begin()+anchor);Row bin={x};
   int room=cap-x;
   while(a.size()&&room>=a.front()){
     int p=upper_bound(a.begin(),a.end(),room)-a.begin()-1,q=-1,v=a[p],ties=1;
     for(int l=0,r=p;l<r;){
       int s=a[l]+a[r];
       if(s>room){--r;continue;}
       if(s>v)ties=0;
       if(s>=v && gen()%(++ties)==0)p=l,q=r,v=s;
       ++l;
     }
     room-=v;
     if(q>=0)bin.push_back(a[q]),a.erase(a.begin()+q);
     bin.push_back(a[p]);a.erase(a.begin()+p);
   }
   b.push_back(bin);
 }
 return b;
}
#include "repair.hpp"
void output(string name,string method,Sol b,int attempts,double elapsed){
 cout<<name<<" "<<method<<" "<<b.size()<<" "<<attempts<<" "<<elapsed;
 for(auto &r:b){cout<<" ";for(int x:r)cout<<x<<",";}cout<<endl;
}
int main(int argc,char**argv){
 if(argc<3)return 2;
 string name;int n;
 while(cin>>name>>cap>>n){
   Row a(n);int sum=0;for(auto &x:a)cin>>x,sum+=x;lower=(sum+cap-1)/cap;
   Sol common=bfd(a);output(name,"BFD",common,1,0);
   for(int alg=0;alg<atoi(argv[2]);alg++){
     gen.seed(541);int k=0;double start=clock();endtime=start+atof(argv[1])*CLOCKS_PER_SEC/1000;
     Sol best=common;
     bool tight=sum==lower*cap && n==3*lower && 4*(*min_element(a.begin(),a.end()))>=cap && 2*(*max_element(a.begin(),a.end()))<cap;
     if(alg && tight){
       for(;k<10;k++){auto b=fillbin(a,k);if(b.size()<best.size())best=b;}
       Cover cover(a);
       while(intime()&&best.size()>lower){
         ++k;cover.steps=0;
         if(cover.solve(n))best=cover.cur;
       }
     }else if(alg){
       Sol cur=best;
       while(intime() && best.size()>lower){
         ++k;
         auto b=(k%244==1||k<=4)?fillbin(a,k):mix(cur,k);
         if(b.size()<best.size() || (b.size()==best.size() && loss(b)>loss(best)))best=b;
         if(k%244==1 || b.size()<cur.size() || (b.size()==cur.size() && (loss(b)>=loss(cur)||gen()%7==0)))cur=b;
         if(k%61==0)cur=best;
       }
     }else while(intime() && best.size()>lower){
       auto b=fillbin(a,k++);
       if(b.size()<best.size())best=b;
     }
     output(name,alg?"repair":"pairs",best,k,1000.*(clock()-start)/CLOCKS_PER_SEC);
   }
 }
}
