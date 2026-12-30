// A measured mix. Count the fraction of very short gaps (hot bursts)
// and medium gaps (recurrent scans). Keep a single live queue and one
// ghost record per slot. Statistics are exponentially smoothed in time.
struct Blend{
 struct Rec{int last=0,freq=0;double heat=0,rank=0;It it;};
 unordered_map<Key,Rec> m;
 set<pair<double,Key>> q;
 list<Key> ghosts;
 double shortRate=0,repeatRate=0;
 int t=0,c;
 Blend(int cap):c(cap){}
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
   shortRate+=((r.last&&gap<c*.10)-shortRate)/c;
   repeatRate+=((r.last&&gap>=c*.10&&gap<3*c)-repeatRate)/c;
   if(r.last)r.freq=min(8,r.freq+(gap>4?3:1));
   if(gap>8*c)r.freq/=2;
   r.heat=r.heat*exp(-gap/(6.*c))+(r.last&&gap<4?.22:1.);
   double w=clamp((repeatRate-shortRate*1.6-.16)*5.,0.,1.);
   r.last=t;r.rank=t+c*((1.-w)*r.freq*.5+w*6.*log(r.heat));
   q.insert({r.rank,x});m[x]=r;return hit;
 }
};
