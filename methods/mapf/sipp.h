#pragma once
#include "grid.h"
// Safe-interval A* with vertex conflicts and head-on edge swaps forbidden.
// A cell occupied at the end of a path stays reserved indefinitely.
struct Event{int time,src;bool park;};
struct Window{int a,b,in_from;int best=INF;};
struct Node{int pos,iv,t,prev;};
struct Sipp{
    const Map &m;
    vector<vector<Event>> events;
    vector<vector<Window>> freeAt;
    vector<int> touched;
    vector<Window*> changed;
    int expanded=0,planned=0,budget=0;
    Sipp(const Map&m):m(m),events(m.n),freeAt(m.n){}
    void reset(int allowance){
        for(auto v:touched){events[v].clear();freeAt[v].clear();}
        touched.clear();expanded=planned=0;budget=allowance;
    }
    void reserve(const Path&p){
        for(int i=0;i<int(p.size());i++){
            auto v=p[i];auto &z=events[v];
            if(z.empty())touched.push_back(v);
            freeAt[v].clear();
            auto j=lower_bound(z.begin(),z.end(),i,[](auto &e,int t){return e.time<t;});
            z.insert(j,{i,i?p[i-1]:-1,i+1==int(p.size())});
        }
    }
    vector<Window>& windows(int v){
        auto &z=freeAt[v];
        if(z.empty()){
            int a=0;
            for(auto e:events[v]){
                if(a<e.time)z.push_back({a,e.time-1,e.src});
                if(e.park)return z;
                a=e.time+1;
            }
            z.push_back({a,INF,-1});
        }
        return z;
    }
    Path plan(int s,int g,const vector<int>&h){
        planned++;
        if(windows(s).empty()||windows(s).front().a>0)return {};
        using Key=array<int,3>;
        priority_queue<Key,vector<Key>,greater<Key>> q;
        vector<Node> pool;
        auto push=[&](int x,int i,int t,int prev){
            auto &win=freeAt[x][i]; if(t>=win.best)return;
            if(win.best==INF)changed.push_back(&win);
            win.best=t;
            q.push({t+h[x],h[x],(int)pool.size()});pool.push_back({x,i,t,prev});
        };
        push(s,0,0,-1);Path path;
        while(!q.empty()&&expanded<budget){
            auto [f,hh,k]=q.top();q.pop();
            auto [v,iv,t,prev]=pool[k];auto w=freeAt[v][iv];
            if(t>w.best)continue;
            expanded++;
            if(v==g&&w.b==INF){
                path.resize(t+1);
                int stop=t+1;
                for(int u=k;u!=-1;u=pool[u].prev){
                    auto a=pool[u];fill(path.begin()+a.t,path.begin()+stop,a.pos);stop=a.t;
                }
                break;
            }
            for(int u:m.nb[v]){
                auto &ws=windows(u);
                for(int i=0;i<int(ws.size());i++){
                    auto &a=ws[i];
                    if(a.b<=t)continue;
                    int nt=max(t+1,a.a);
                    if(nt>w.b+1)break;
                    if(nt==w.b+1&&w.in_from==u)continue; // opposed edge
                    push(u,i,nt,k);
                }
            }
        }
        for(auto x:changed)x->best=INF;
        changed.clear();return path;
    }
};
