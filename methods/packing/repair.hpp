// If total volume is tight and all bins must be triples, use exact-fill
// patterns. Choose the size with the fewest available patterns per copy.
struct Cover{
 struct Triple{int x,y,z;};
 Row count,values;
 vector<Triple> pats;
 vector<Row> at;
 Sol cur;
 int steps;
 Cover(Row a):count(cap+1),at(cap+1){
   for(int x:a)if(!count[x]++)values.push_back(x);
   sort(values.rbegin(),values.rend());
   for(int x:values)for(int y:values)if(x>=y){
     int z=cap-x-y;if(z<0||z>y||!count[z])continue;
     int i=pats.size();pats.push_back({x,y,z});
     at[x].push_back(i);if(y!=x)at[y].push_back(i);if(z!=y)at[z].push_back(i);
   }
 }
 bool ok(int i){
   auto [x,y,z]=pats[i];
   return count[x]>(x==y)+(x==z) && count[y]>(y==z) && count[z];
 }
 bool solve(int left){
   if(!left)return true;
   if(++steps>240||(!(steps%16)&&!intime()))return false;
   int pick=-1; double low=1e10;
   for(int x:values)if(count[x]){
     int r=0;
     for(int i:at[x])if(ok(i)&&++r>low*count[x])break;
     if(!r)return false;
     if(r<low*count[x])low=double(r)/count[x],pick=x;
   }
   Row choices;
   for(int i:at[pick])if(ok(i))choices.push_back(i);
   shuffle(choices.begin(),choices.end(),gen);
   for(int i:choices){
     auto [x,y,z]=pats[i];
     --count[x];--count[y];--count[z];cur.push_back({x,y,z});
     if(solve(left-3))return true;
     cur.pop_back();++count[x];++count[y];++count[z];
     if(steps>240)break;
   }
   return false;
 }
};
// Break up a mix of partly filled and good bins, then recombine contents.
Sol mix(Sol b,int k){
 int n=b.size(),take=min(n,4+int(gen()%max(1,min(65,n/2))));
 vector<pair<int,int>> order;
 for(int i=0;i<n;i++){
   int gap=cap;for(int x:b[i])gap-=x;
   order.emplace_back(gap+gen()%(1+(k%4)*25),i);
 }
 nth_element(order.begin(),order.end()-take,order.end());
 Row pool;Sol keep;
 for(int j=0;j<n;j++){
   auto &r=b[order[j].second];
   if(j>=n-take)pool.insert(pool.end(),r.begin(),r.end());
   else keep.push_back(r);
 }
 auto t=fillbin(pool,k);
 keep.insert(keep.end(),t.begin(),t.end());
 return keep;
}
long loss(const Sol &b){
 long s=0;
 for(auto &v:b){int r=cap;for(int x:v)r-=x;s+=r*r;}
 return s;
}
