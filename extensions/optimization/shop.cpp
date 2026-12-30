// Input: only machine/time pairs, dimensions. No reference values.
#include <algorithm>
#include <cassert>
#include <chrono>
#include <iostream>
#include <random>
#include <string>
#include <vector>
#include <unordered_map>
#include <cstdint>
using namespace std;
using V=vector<int>;
int J,M,N,used=0,budget,mode,seed;
V ma,p,rem,queue1,degree;
int split=0,front=0;
mt19937 rng;
int randomInt(int n){ return int(rng()%n); }
uint64_t arc(int a,int b){
 if(a<0 || b<0)return 0;
 uint64_t x=uint64_t(a*N+b)+0x9e3779b97f4a7c15ULL;
 x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
 x=(x^(x>>27))*0x94d049bb133111ebULL;
 return x^(x>>31);
}
struct State{
 uint64_t fingerprint=0;
 V next,prev,end; int value;
 State():next(N,-1),prev(N,-1),end(N),value(100000000){}
 void link(int a,int b){
   if(a>=0)next[a]=b;
   if(b>=0)prev[b]=a;
 }
 void flip(int a,int b){
   assert(next[a]==b);
   int x=prev[a], y=next[b];
   if(mode>=4)fingerprint^=arc(x,a)^arc(a,b)^arc(b,y)^arc(x,b)^arc(b,a)^arc(a,y);
   link(x,b);link(b,a);link(a,y);
 }
 void eval(){
   ++used;
   int tail=0;
   for(int x=0;x<N;++x){
     degree[x]=(x%M>0)+(prev[x]>=0);
     if(!degree[x])queue1[tail++]=x;
   }
   value=0;
   for(int i=0;i<tail;++i){
     int x=queue1[i],a=prev[x],b=next[x];
     end[x]=p[x]+max(a<0?0:end[a],x%M?end[x-1]:0);
     value=max(value,end[x]);
     if(b>=0 && --degree[b]==0)queue1[tail++]=b;
     if(x%M!=M-1 && --degree[x+1]==0)queue1[tail++]=x+1;
   }
   assert(tail==N);
 }
 // Giffler-Thompson. First schedule uses most work remaining, later
 // restarts vary the weight of remaining work, processing and release.
 void build(int trial){
   V t(J),mt(M),last(M,-1),idx(J);
   for(int j=0;j<J;j++)idx[j]=j*M;
   fill(next.begin(),next.end(),-1);fill(prev.begin(),prev.end(),-1);
   int r=trial?randomInt(5):0;
   V rank(J,0);
   if(split){
     for(int j=0;j<J;j++){
       int head=rem[j*M]-rem[j*M+split],tail=rem[j*M+split];
       rank[j]=tail-head;
       if(trial)rank[j]+=randomInt(160);
     }
   }
   for(int i=0;i<N;i++){
     int finish=100000000,k=-1;
     for(int j=0;j<J;j++)if(idx[j]<(j+1)*M){
       int x=idx[j],c=max(t[j],mt[ma[x]])+p[x];
       if(c<finish){finish=c;k=ma[x];}
     }
     int pick=-1,best=-100000000;
     for(int j=0;j<J;j++)if(idx[j]<(j+1)*M && ma[idx[j]]==k && (t[j]<finish || (p[idx[j]]==0 && t[j]==finish))){
       int x=idx[j];
       int score=(r==0?rem[x]:r==1?rem[x]-p[x]:r==2?-p[x]:r==3?rem[x]-t[j]:0);
       if(trial)score+=randomInt(130);
       if(split && trial)score=rank[j]+(trial ? randomInt(65) : 0);
       if(score>best){pick=j;best=score;}
     }
     assert(pick>=0);
     int x=idx[pick]++;
     mt[k]=t[pick]=max(t[pick],mt[k])+p[x];
     link(last[k],x);last[k]=x;
   }
   if(mode>=4){
     fingerprint=0;
     for(int x=0;x<N;++x)fingerprint^=arc(x,next[x]);
   }
   eval();
 }
 V neighborhood() const{
   // N5 from a random critical path, oriented backwards.
   int x=-1,k=0;
   for(int j=M-1;j<N;j+=M)if(end[j]==value && randomInt(++k)==0)x=j;
   V path,moves;
   while(x>=0){
     path.push_back(x);
     int a=prev[x],b=x%M?x-1:-1;
     if(a<0)x=b;
     else if(b<0 || end[a]>end[b] || (end[a]==end[b] && randomInt(2)))x=a;
     else x=b;
   }
   reverse(path.begin(),path.end());
   int n=int(path.size());
   for(int i=0,h;i<n;i=h){
     h=i+1;while(h<n && ma[path[h]]==ma[path[i]])++h;
     if(h-i<2)continue;
     if(i>0)moves.push_back(path[i]);
     if(h<n && (h-i>2 || i==0))moves.push_back(path[h-2]);
   }
   return moves;
 }
};
int main(int argc,char**argv){
 assert(argc==4);
 mode=stoi(argv[1]);budget=stoi(argv[2]);seed=stoi(argv[3]);rng.seed(seed);
 cin>>J>>M;N=J*M;
 for(auto v:{&ma,&p,&rem,&queue1,&degree})v->resize(N);
 for(int i=0;i<N;i++)cin>>ma[i]>>p[i];
 for(int i=N-1;i>=0;i--)rem[i]=p[i]+(i%M==M-1?0:rem[i+1]);
 if(mode>=5){
   for(int k=M/3;k<=M-M/3;k++){
     V mask(M);bool same=true;
     for(int i=0;i<k;i++)mask[ma[i]]=1;
     for(int j=1;j<J;j++)for(int i=0;i<k;i++)same&=mask[ma[j*M+i]];
     if(same){split=k;break;}
   }
   front=mode==6 ? 64 : 0;
   mode=3;
 }
 auto start=chrono::steady_clock::now();
 State s,best,test,chosen;
 int kick=0;
 int restarts=0,stuck=0,side=0,worse=0,better=0,steps=0,last=0,initial=0;
 V tabu(N*N,0);
 unordered_map<uint64_t,int> seen;
 auto save=[&](const State& q){
   if(q.value<best.value){
     best=q;last=steps;
     cerr<<used<<" "<<best.value<<" "<<steps<<" "<<restarts<<" "<<side<<" "<<worse<<"\n";
   }
 };
 while(used<budget){
   if(mode>=3 && restarts && restarts%9){
     s=best;kick=2+randomInt(5);restarts++;
   } else {s.build(restarts++);kick=0;}
   if(!initial)initial=s.value;
   save(s);
   if(mode==0)continue;
   if(split && front && restarts==1){
     for(int i=0;i<front && used<budget;i++){s.build(restarts++);save(s);}
     s=best;
   }
   if(mode>=2)fill(tabu.begin(),tabu.end(),0);
   last=steps;
   while(used<budget){
     if(mode>=4)seen[s.fingerprint]++;
     auto moves=s.neighborhood();
     int av=-1,bv=-1,ties=0,score=100000000;
     if(!moves.empty() && kick>0){
       moves={moves[randomInt(int(moves.size()))]};kick--;
     }
     for(int a:moves){
       int b=s.next[a];
       test=s;test.flip(a,b);test.eval();
       bool accept=mode<2 || tabu[a*N+b]<=steps || test.value<best.value;
       save(test);
       int rank=test.value;
       if(mode>=4){
         if(auto it=seen.find(test.fingerprint);it!=seen.end())rank+=1000*it->second;
         if(!accept)rank+=100;
         accept=true;
       }
       if(accept && rank<=score){
         if(rank<score)ties=0;
         if(randomInt(++ties)==0){chosen=test;av=a;bv=b;score=rank;}
       }
       if(used==budget)break;
     }
     if(av<0 || (mode==1 && chosen.value>=s.value)){stuck++;break;}
     if(chosen.value>s.value)worse++;else if(chosen.value==s.value)side++;else better++;
     steps++;
     if(mode>=2)tabu[bv*N+av]=steps+5+randomInt(6);
     s=chosen;
     if(steps-last>(mode>=3 ? 75 : 150))break;
   }
 }
 auto us=chrono::duration_cast<chrono::microseconds>(chrono::steady_clock::now()-start).count();
 cout<<used<<' '<<initial<<' '<<best.value<<' '<<restarts<<' '<<stuck<<' '<<side<<' '<<worse<<' '<<better<<' '<<us<<'\n';
 for(int x=0;x<N;x++)cout<<best.end[x]-p[x]<<' ';
 cout<<"\n";
}
