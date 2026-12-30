// Decay evidence in request time. Give greater credit to references that
// are separated in time, compared with a burst to one object.
struct Decay{
 struct Rec{int last=0;double heat=0,rank=0;It it;};
 unordered_map<Key,Rec> m;
 set<pair<double,Key>> q;
 list<Key> ghosts;
 int t=0,c;
 Decay(int cap):c(cap){}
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
   double gap=t-r.last,h=6.*c;
   r.heat=r.heat*exp(-gap/h)+(r.last && gap<4?.22:1.);
   r.last=t;r.rank=t+h*log(r.heat);
   q.insert({r.rank,x});m[x]=r;return hit;
 }
};
