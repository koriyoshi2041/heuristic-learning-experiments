#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
using W=uint64_t;
struct Car{
    int home,stride,start,len;
    W mask[6]{};
};
struct Result{int expanded=0;vector<pair<int,int>> path;};
struct Puzzle{
    vector<Car> a;
    W start=0,startOcc=0;
    string letters;
    Puzzle(string s){
        for(char c='A';c<='Z';++c){
            int x=s.find(c);if(x<0)continue;
            int y=s.find(c,x+1),d=y-x,n=count(s.begin(),s.end(),c);assert((d==1||d==6)&&(n==2||n==3));
            int p=d==1?x%6:x/6;
            Car t{x-p*d,d,p,n};
            for(int j=0;j<=6-n;j++)for(int k=0;k<n;k++)t.mask[j]|=W(1)<<(t.home+(j+k)*d);
            start|=W(p)<<(3*a.size());startOcc|=t.mask[p];letters+=c;
            a.push_back(t);
        }
        assert(letters.front()=='A'&&a.front().home==12&&a.front().len==2&&a.front().stride==1);
    }
    // Monotone over-approximation. If true, the target must reverse somewhere.
    bool must(){
        int n=a.size();array<int,20> poses{};
        for(int i=0;i<n;i++)poses[i]=1<<a[i].start;
        for(int x=a[0].start;x<4;x++){
            bool change=true;
            while(change){
                change=false;
                W fixed=a[0].mask[x];
                for(int i=1;i<n;i++){
                    W core=~W(0);
                    for(int z=poses[i];z;z&=z-1)core&=a[i].mask[__builtin_ctz(z)];
                    fixed|=core;
                }
                for(int i=1;i<n;i++){
                    int last=6-a[i].len,old=poses[i];
                    for(int z=old;z;z&=z-1){
                        int y=__builtin_ctz(z);
                        for(int j:{y-1,y+1})if(j>=0&&j<=last&&!(a[i].mask[j]&~a[i].mask[y]&fixed))poses[i]|=1<<j;
                    }
                    change|=poses[i]!=old;
                }
            }
            for(int i=1;i<n;i++){
                for(int z=poses[i];z;z&=z-1){
                    int j=__builtin_ctz(z);
                    if(a[i].mask[j]&a[0].mask[x+1])poses[i]^=1<<j;
                }
                if(!poses[i])return true;
            }
        }
        return false;
    }
    int h(W s,W occ){
        int x=s&7;
        if(x==4)return 0;
        // Each vertical car in the way must move at least once. There are
        // no other horizontal pieces ahead of A in a solvable instance.
        W road=((W(1)<<(4-x))-1)<<(14+x);
        return 1+__builtin_popcountll(occ&road);
    }
    Result solve(bool mono,int cap=1000000){
        Result r;
        struct Node{W s,occ;int g,prev,i,d;};
        vector<Node>pool;using Key=array<int,3>;priority_queue<Key,vector<Key>,greater<Key>>q;unordered_map<W,int>dist;
        auto put=[&](W s,W occ,int g,int prev,int i,int d){
            auto [it,isnew]=dist.emplace(s,g);
            if(!isnew&&it->second<=g)return;
            it->second=g;int b=h(s,occ);
            q.push({b+g,b,int(pool.size())});pool.push_back({s,occ,g,prev,i,d});
        };
        put(start,startOcc,0,-1,0,0);
        while(!q.empty()&&r.expanded<cap){
            auto [f,b,k]=q.top();q.pop();
            auto [s,occ,g,prev,id,d]=pool[k];
            if(g>dist.at(s))continue;
            if(!b){
                for(int j=k;pool[j].prev>=0;j=pool[j].prev)r.path.emplace_back(pool[j].i,pool[j].d);
                reverse(r.path.begin(),r.path.end());break;
            }
            r.expanded++;
            for(int i=0;i<a.size();i++){
                auto &t=a[i];int y=(s>>(3*i))&7;
                W other=occ^t.mask[y],trunc=s^(W(y)<<(3*i));
                for(int d:{-1,1}){
                    if(mono&&i==0&&d<0)continue;
                    for(int j=y+d;j>=0&&j+t.len<=6;j+=d){
                        if(t.mask[j]&other)break;
                        put(trunc|(W(j)<<(3*i)),other|t.mask[j],g+1,k,i,j-y);
                    }
                }
            }
        }
        return r;
    }
};
int main(int argc,char**argv){
    ofstream tr(argv[1]);int i;string b;
    cout<<"id,offset,signal,full,mono,full_n,mono_n,check_us,full_us,mono_us\n";
    while(cin>>i>>b){
        Puzzle p(b);auto t=clock();bool cut=p.must();auto u=clock();
        Result a,c;double at,ct;
        for(int z:{0,1}){
            auto t0=clock();
            if((z+i)%2){a=p.solve(false);at=(clock()-t0)*1e6/CLOCKS_PER_SEC;}
            else {c=p.solve(true);ct=(clock()-t0)*1e6/CLOCKS_PER_SEC;}
        }
        assert(!a.path.empty()&&(!cut||c.path.empty())&&c.expanded<1000000);
        cout<<i<<','<<p.a[0].start<<','<<cut<<','<<a.path.size()<<','<<c.path.size()<<','<<a.expanded<<','<<c.expanded<<','<<(u-t)*1e6/CLOCKS_PER_SEC<<','<<at<<','<<ct<<'\n';
        for(auto x:{&a,&c}){
            tr<<i;for(auto [j,d]:x->path)tr<<' '<<p.letters[j]<<d;
            tr<<"\n";
        }
    }
}
