#pragma once
#include <algorithm>
#include <array>
#include <chrono>
#include <ctime>
#include <cmath>
#include <deque>
#include <fstream>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
using namespace std;
struct Clock{using time_point=clock_t;static clock_t now(){return std::clock();}};
using Path = vector<int>;
constexpr int INF = 10000000;
double us(Clock::time_point t){return double(Clock::now()-t)*1e6/CLOCKS_PER_SEC;}
struct Pair {int s,g;};
struct Map{
    int w,h,n,trials;
    string name;
    vector<vector<int>> nb;
    vector<int> cells;
    vector<int> tin,lo,tout,parent;
    int tick=0;
    bool load(){
        if(!(cin>>name>>w>>h>>trials))return false;
        n=w*h; nb.assign(n,{});cells.clear();
        vector<string> rows(h);for(auto &r:rows)cin>>r;
        auto ok=[&](int x,int y){return x>=0&&y>=0&&x<w&&y<h&&string(".GS").find(rows[y][x])!=string::npos;};
        for(int y=0;y<h;y++)for(int x=0;x<w;x++)if(ok(x,y)){
            int v=y*w+x;cells.push_back(v);
            for(auto [a,b]:array<pair<int,int>,4>{{{1,0},{0,1},{-1,0},{0,-1}}})if(ok(x+a,y+b))nb[v].push_back((y+b)*w+x+a);
        }
        return true;
    }
    void dfs(int x,int p){
        tin[x]=lo[x]=++tick;parent[x]=p;
        for(int u:nb[x])if(u!=p){
            if(!tin[u]){dfs(u,x);lo[x]=min(lo[x],lo[u]);}
            else lo[x]=min(lo[x],tin[u]);
        }
        tout[x]=tick;
    }
    void index(){
        tick=0;tin.assign(n,0);lo.assign(n,0);tout.assign(n,0);parent.assign(n,-1);
        for(int v:cells)if(!tin[v])dfs(v,-1);
    }
    int side(int cut,int x)const{
        // Child subtrees without a back edge above cut become isolated.
        for(int u:nb[cut])if(parent[u]==cut&&lo[u]>=tin[cut]&&tin[u]<=tin[x]&&tin[x]<=tout[u])return u;
        return -1;
    }
    bool blocks(int cut,int a,int b)const{return cut==a||cut==b||side(cut,a)!=side(cut,b);}
    vector<int> dist(int g,int wall=-1)const{
        vector<int>d(n,INF),q(n); d[g]=0;q[0]=g;
        int end=1;
        for(int i=0;i<end;i++){
            int x=q[i];
            for(int u:nb[x])if(u!=wall&&d[u]==INF){d[u]=d[x]+1;q[end++]=u;}
        }
        return d;
    }
    Path route(int s,const vector<int>&h)const{
        if(h[s]==INF)return {};
        Path p{s};
        while(h[s]){for(int u:nb[s])if(h[u]<h[s]){s=u;p.push_back(s);break;}}
        return p;
    }
};
void write_path(ostream&f,const Path&p){
    for(int i=0;i<int(p.size());i++)f<<(i?" ":"")<<p[i];
    f<<"\n";
}
