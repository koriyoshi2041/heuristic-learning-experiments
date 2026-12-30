#include <cstdint>
// Boxoban. A transition is a push and any necessary walking beforehand.
#include <algorithm>
#include <array>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
using Boxes = array<int,4>;
const int D[] = {-10,10,-1,1};
const char *dirs = "udlr";
struct State { Boxes b; int p,prev,dir,g; };
struct Flood {
    int path[100],length[100],c;
    Flood(int start, const bool *block) {
        fill_n(path,100,-1); int q[100], n=1; q[0]=c=start; path[start]=4;length[start]=0;
        for(int i=0;i<n;i++) for(int k=0;k<4;k++) {
            int v=q[i]+D[k];
            if(!block[v]&&path[v]<0) {
                q[n++]=v; c=min(c,v); path[v]=k; length[v]=length[q[i]]+1;
            }
        }
    }
};
struct Board {
    bool wall[100]={}, goal[100]={};
    int dist[4][100];
    short side[4][100][100];
    State root;
    int expanded=0;
    Board(string grid,int mode){
        if(mode==-1) mode=3;
        root={ {},-1,-1,-1,0 };
        Boxes targets;
        int b=0,t=0;
        for(int i=0;i<100;i++){
            char c=grid[i];
            wall[i]=c=='#';
            if(c=='@') root.p=i;
            if(c=='$') root.b[b++]=i;
            if(c=='.') targets[t++]=i,goal[i]=true;
        }
        if(b!=4 || t!=4 || root.p<0) throw runtime_error("level");
        for(int j=0;j<4;j++){
            int a=targets[j];
            for(int i=0;i<100;i++) dist[j][i]=abs(i%10-a%10)+abs(i/10-a/10);
            // From a goal walk backwards through hypothetical pushes.
            // A push into x requires space at x-d for the box and x-2d for the player.
            if(mode>=1){
                fill_n(dist[j],100,1000); dist[j][a]=0;
                int q[100]={a},n=1;
                for(int i=0;i<n;i++)for(int d:D){
                    int x=q[i],v=x-d;
                    if(!wall[v] && !wall[v-d] && dist[j][v]==1000){
                        dist[j][v]=dist[j][x]+1; q[n++]=v;
                    }
                }
            }
            if(mode>=3){
                // Single-box reverse search, now keeping the player's side of each corridor.
                for(auto& line:side[j]) fill_n(line,100,1000);
                for(int p=0;p<100;p++)side[j][a][p]=0;
                queue<pair<int,int>> q;
                for(int d:D) if(!wall[a+d]) q.push({a,a+d});
                for(;!q.empty();q.pop()){
                    auto [x,p]=q.front();
                    wall[x]=true; Flood reachable(p,wall); wall[x]=false;
                    for(int d:D){
                        int v=x-d,w=v-d;
                        if(reachable.path[v]<0 || wall[w] || side[j][v][w]!=1000) continue;
                        wall[v]=true; Flood next(w,wall);wall[v]=false;
                        for(int k=0;k<100;k++) if(next.path[k]>=0)
                            side[j][v][k]=side[j][x][p]+1;
                        q.push({v,w});
                    }
                }
            }
        }
    }
    // A filled 2x2 block cannot be disturbed by pushing from outside.
    bool locked(int a,const bool* occ){
        for(int x:{-1,1}) for(int y:{-10,10}){
            int u=a+x,v=a+y,w=a+x+y;
            if(occ[u]&&occ[v]&&occ[w] && (!goal[a] ||
               (!wall[u]&&!goal[u])||(!wall[v]&&!goal[v])||(!wall[w]&&!goal[w]))) return true;
        }
        return false;
    }
    int estimate(Boxes b,int p,int mode){
        // Choose one distinct destination per box.
        int best=10000;
        do {
            int h=0; for(int i=0;i<4;i++) h+=mode>=3 ? side[i][b[i]][p] : dist[i][b[i]];
            best=min(best,h);
        } while(next_permutation(b.begin(),b.end()));
        return best;
    }
    string trace(const vector<State>& states, int id){
        string s;
        while(id){
            State v=states[id]; id=v.prev;
            State u=states[id]; bool occ[100]; copy_n(wall,100,occ);
            for(int b:u.b) occ[b]=true;
            Flood area(u.p,occ);
            s+=toupper(dirs[v.dir]);
            for(int p=v.p-D[v.dir];p!=u.p;){
                int k=area.path[p]; s+=dirs[k]; p-=D[k];
            }
        }
        reverse(s.begin(),s.end()); return s;
    }
    string solve(int budget,int mode){
        priority_queue<array<int,3>> q;
        vector<State> states;
        unordered_map<uint64_t,int> seen;
        auto add=[&](State v,const bool *block){
            Flood f(v.p,block);
            uint64_t key=mode>=4 ? v.p : f.c; for(int b:v.b)key=key*100+b;
            auto [entry,fresh]=seen.emplace(key,v.g);
            if(!fresh && (mode<4 || entry->second<=v.g)) return;
            entry->second=v.g;
            int h=estimate(v.b,v.p,mode==-1 ? 3 : mode);
            if(h>=1000) return;
            if(mode>=4 && v.g+h>120) return;
            int weight=mode>=4 ? mode : 3;
            q.push({-v.g-weight*h,-h,(int)states.size()}); states.push_back(v);
        };
        bool block[100]; copy_n(wall,100,block);
        for(int b:root.b)block[b]=true;
        add(root,block);
        while(!q.empty() && expanded<budget){
            int id=q.top()[2], h=-q.top()[1]; q.pop();
            if(h==0) return trace(states,id);
            if(mode>=4){
                uint64_t key=states[id].p;
                for(int b:states[id].b)key=key*100+b;
                if(seen[key] < states[id].g) continue;
            }
            expanded++;
            State u=states[id]; copy_n(wall,100,block);
            for(int b:u.b) block[b]=true;
            Flood area(u.p,block);
            for(int i=0;i<4;i++) for(int k=0;k<4;k++){
                int b=u.b[i],a=b+D[k];
                if(block[a] || area.path[b-D[k]]<0) continue;
                if(mode==-1 && goal[b]) continue;
                Boxes bs=u.b; bs[i]=a; sort(bs.begin(),bs.end());
                block[a]=true;block[b]=false;
                if((mode>=0&&mode<2) || !locked(a,block)) add({bs,b,id,k,u.g+1+(mode>=4 ? area.length[b-D[k]]:0)},block);
                block[b]=true;block[a]=false;
            }
        }
        return "-";
    }
};
int main(int argc,char**argv){
    if (argc < 3) return 2;
    int mode=stoi(argv[1]),budget=stoi(argv[2]),n=0;
    string s;
    while(getline(cin,s)){
        if(s.empty() || s.front()!=';') continue;
        string grid,row;
        for(int i=0;i<10;i++){ getline(cin,row);grid+=row; }
        Board world(grid,mode);
        string path=world.solve(budget,mode);
        if(argc>=4 && (path=="-" || path.size()>120)){
            int extra=stoi(argv[3]);
            int prev=world.expanded; world.expanded=0;
            string alt=world.solve(60000,extra);
            if(alt!="-") path=alt;
            world.expanded+=prev;
        }
        cout<<n++<<" "<<world.expanded<<" "<<path<<"\n";
    }
}
