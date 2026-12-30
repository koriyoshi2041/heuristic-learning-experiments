#include <list>
#include <set>
#include <tuple>
#include <queue>
#include <unordered_map>
#include <vector>
#include <iostream>
#include <algorithm>
#include <cassert>
#include <cmath>
using namespace std;
using Key=unsigned;
using It=list<Key>::iterator;
struct LRU{
 list<Key> l;unordered_map<Key,It> m;
 int cap;
 LRU(int c):cap(c){}
 bool get(Key x){
   auto i=m.find(x);
   if(i!=m.end()){l.splice(l.end(),l,i->second);return true;}
   if(l.size()==cap){m.erase(l.front());l.pop_front();}
   l.push_back(x);m[x]=prev(l.end());return false;
 }
};
struct Sieve{
 list<Key> l;unordered_map<Key,bool> b;It hand;
 int cap;
 Sieve(int c):hand(l.end()),cap(c){}
 bool get(Key x){
   auto i=b.find(x);
   if(i!=b.end()){i->second=true;return true;}
   if(l.size()==cap){
     for(;;){
       if(hand==l.end())hand=l.begin();
       auto k=hand++;auto z=b.find(*k);
       if(z->second)z->second=false;
       else{b.erase(z);l.erase(k);break;}
     }
   }
   l.push_back(x);b[x]=false;return false;
 }
};
struct ARC{
 list<Key> L[4];unordered_map<Key,pair<int,It>> m;int cap; double p=0;
 ARC(int c):cap(c){}
 int n(int k){return L[k].size();}
 void add(Key x,int k){L[k].push_back(x);m[x]={k,prev(L[k].end())};}
 void drop(int k){m.erase(L[k].front());L[k].pop_front();}
 void replace(int side){
   int j=n(0)>0 && (n(0)>p||(side==3&&n(0)==p)) ? 0:1;
   Key y=L[j].front();drop(j);add(y,j+2);
 }
 bool get(Key x){
   auto i=m.find(x);
   if(i!=m.end()){
     auto [k,it]=i->second;
     if(k==2){p=min(double(cap),p+max(1.,double(n(3))/n(2)));replace(k);}
     if(k==3){p=max(0.,p-max(1.,double(n(2))/n(3)));replace(k);}
     L[k].erase(it);add(x,1);return k<2;
   }
   if(n(0)+n(2)==cap){
     if(n(0)<cap){drop(2);replace(-1);}else drop(0);
   }else if(m.size()>=cap){
     if(m.size()==2*cap)drop(3);
     replace(-1);
   }
   add(x,0);return false;
 }
};
// One resident entry and at most one ghost per slot.
struct Reuse{
 struct Rec{int last=0,heat=0,rank=0;It it;};
 unordered_map<Key,Rec> m;
 set<pair<int,Key>> q;
 list<Key> ghosts;
 int t=0,c;
 Reuse(int cap):c(cap){}
 bool get(Key x){
   ++t;auto z=m.find(x);
   bool hit=z!=m.end() && z->second.rank;
   Rec r;
   if(z!=m.end()){
     r=z->second;
     if(hit)q.erase({r.rank,x});
     else ghosts.erase(r.it);
   }
   if(!hit && q.size()==c){
     auto [rank,y]=*q.begin();q.erase(q.begin());
     ghosts.push_back(y);auto &old=m.at(y);old.rank=0;old.it=prev(ghosts.end());
     if(ghosts.size()>c){m.erase(ghosts.front());ghosts.pop_front();}
   }
   int gap=t-r.last;
   if(r.last)r.heat=min(8,r.heat+(gap>4?3:1));
   if(gap>8*c)r.heat/=2;
   r.last=t;r.rank=t+r.heat*c/2;
   q.insert({r.rank,x});m[x]=r;return hit;
 }
};
// Classical offline farthest-next-use bound, compulsory insertion.
int oracle(const vector<Key>& a,int c){
 vector<int> next(a.size());unordered_map<Key,int> last;
 for(int i=int(a.size())-1;i>=0;i--){
   auto x=a[i];next[i]=last.count(x)?last[x]:a.size()+i;last[x]=i;
 }
 set<int> q;int miss=0;
 for(int i=0;i<a.size();i++){
   if(!q.erase(i)){miss++;if(q.size()==c)q.erase(prev(q.end()));}
   q.insert(next[i]);
 }
 return miss;
}
#include "v2.hpp"
#include "blend.hpp"
template<class P> int run(const vector<Key>& a,int c){P p(c);int k=0;for(auto x:a)k+=!p.get(x);return k;}
int main(int argc,char**argv){
 vector<Key>a;Key x;while(fread(&x,sizeof(x),1,stdin))a.push_back(x);
 cout<<"capacity,MIN,LRU,ARC,SIEVE,Reuse,Decay,Blend"<<endl;
 for(int i=1;i<argc;i++){
   int c=atoi(argv[i]);cout<<c<<","<<oracle(a,c)<<","<<run<LRU>(a,c)<<","<<run<ARC>(a,c)<<","<<run<Sieve>(a,c)<<","<<run<Reuse>(a,c)<<","<<run<Decay>(a,c)<<","<<run<Blend>(a,c)<<endl;
 }
}
