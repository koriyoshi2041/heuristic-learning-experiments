// Same nearest-neighbour seeding and 2-opt descent for all methods.
// Each considered extender, edge swap, relocation or bridge cut consumes budget.
#include <algorithm>
#include <cmath>
#include <ctime>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
using namespace std;
using Tour=vector<int>;
int n,d[451][451],pos[451];
Tour near[451];
mt19937 g;
long long used,budget;
struct End{};
void count_move(){if(used==budget)throw End{};++used;}
int cost(const Tour& t){
    int s=0;
    for(int i=0;i<n;i++)s+=d[t[i]][t[(i+1)%n]];
    return s;
}
Tour start(int a,bool randomize){
    bool seen[451]={};Tour t{a};seen[a]=true;
    while((int)t.size()<n){
        int rank=(randomize && g()%10<2 && int(t.size())+1<n)?1:0;
        for(int x:near[t.back()]){
            count_move();
            if(!seen[x]&&rank--==0){t.push_back(x);seen[x]=true;break;}
        }
    }
    return t;
}
void improve(Tour& t,bool relocate){
    for(int i=0;i<n;i++)pos[t[i]]=i;
    for(;;){
        bool changed=false;
        // Try both cyclic orientations. An improving 2-opt exchange must shorten
        // at least one cut edge relative to its incident new edge.
        for(int sign:{1,-1})for(int a=0;a<n;a++){
            int i=pos[a], b=t[(i+n+sign)%n];
            for(int c:near[a]){
                count_move();
                if(d[a][c]>=d[a][b])break;
                int j=pos[c],e=t[(j+n+sign)%n];
                if(d[a][c]+d[b][e]<d[a][b]+d[c][e]){
                    int l=min(i,j)+(sign==1),r=max(i,j)+(sign==1);
                    reverse(t.begin()+l,t.begin()+r);
                    for(int h=l;h<r;h++)pos[t[h]]=h;
                    changed=true;break;
                }
            }
        }
        if(changed)continue;
        if(!relocate)break;
        for(int x=0;x<n;x++){
            int i=pos[x],l=t[(i+n-1)%n],r=t[(i+1)%n];
            int saved=d[l][x]+d[x][r]-d[l][r];
            int num=0;
            for(int a:near[x]){
                if(++num>12)break;
                count_move();int j=pos[a],b=t[(j+1)%n];
                if(a==l||b==x)continue;
                if(d[a][x]+d[x][b]-d[a][b]<saved){
                    t.erase(t.begin()+i);t.insert(t.begin()+j+(i>j),x);
                    for(int h=min(i,j);h<=max(i,j);h++)pos[t[h]]=h;
                    changed=true;break;
                }
            }
        }
        if(!changed)break;
    }
}
Tour kick(Tour t){
    rotate(t.begin(),t.begin()+g()%n,t.end());
    int a=1+g()%(n/4),b=a+1+g()%(n/4),c=b+1+g()%(n/4);
    count_move();
    Tour s(t.begin(),t.begin()+a);
    s.insert(s.end(),t.begin()+c,t.end());
    s.insert(s.end(),t.begin()+b,t.begin()+c);
    s.insert(s.end(),t.begin()+a,t.begin()+b);
    return s;
}
int main(int argc,char** argv){
    int mode=atoi(argv[1]);g.seed(atoi(argv[2]));
    cin>>n;budget=(long long)n*n*atoi(argv[3]);
    clock_t begin=clock();
    double x[451],y[451];
    for(int i=0;i<n;i++)cin>>x[i]>>y[i];
    for(int i=0;i<n;i++){
        for(int j=0;j<n;j++)if(i!=j){
            d[i][j]=int(hypot(x[i]-x[j],y[i]-y[j])+.5);
            near[i].push_back(j);
        }
        stable_sort(near[i].begin(),near[i].end(),[i](int a,int b){return d[i][a]<d[i][b];});
    }
    Tour best,cur,starts(n);iota(starts.begin(),starts.end(),0);
    int mn=1000000000,zcur=mn,it=0,idx=n;
    try{
        for(;;){
            bool reset=mode<=0||!it;
            if(reset&&idx==n){shuffle(starts.begin(),starts.end(),g);idx=0;}
            Tour t=reset?start(starts[idx++],it>=n):kick(cur);
            improve(t,mode>=2||mode==-1);
            int z=cost(t);++it;
            if(z<mn){best=t;mn=z;}
            if(z<=zcur||(mode>=3&&z<=mn+mn/(n*2)&&!(g()%4))){cur=t;zcur=z;}
            if(mode>=3&&!(g()%15)){cur=best;zcur=mn;}
        }
    }catch(End&){}
    cout<<mn<<" "<<it<<" "<<used<<" "<<double(clock()-begin)/CLOCKS_PER_SEC<<"\n";
    for(int v:best)cout<<v<<" ";cout<<"\n";
}
