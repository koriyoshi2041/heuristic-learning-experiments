// IDA*: UDLR denotes which way the blank moves. Goal 0,1,...,15 (0 blank).
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <numeric>
#include <iostream>
#include <vector>
using namespace std;
using Byte = uint8_t;
using Key = uint32_t;
int version;
int board[16], loc[16], dist[16][16], nbr[16][5], dirs[16][16];
int deltas[]={-4,4,-1,1};
uint16_t adjacency[16];
char path[120];
long long cap, expanded;
int best, limitDepth;
Byte penalty[8][65536];
void init() {
    for(int i=0;i<16;i++) {
        int n=0;
        for(int j=0;j<16;j++)
            dist[i][j]=(i!=0)*(abs(i/4-j/4)+abs(i%4-j%4));
        for(int d=0;d<4;d++){
            int j=i+deltas[d];
            if(j>=0 && j<16 && abs(i%4-j%4)<=1){
                nbr[i][n++]=j; dirs[i][j]="UDLR"[d]; adjacency[i]|=1<<j;
            }
        }
        nbr[i][n]=-1;
    }
    for(int line=0;line<8;line++) for(int code=0;code<65536;code++){
        int lis[4],size=0,total=0;
        for(int i=0;i<4;i++){
            int t=(code>>(4*i))&15;
            if(!t || (line<4?t/4:t%4+4)!=line) continue;
            int p=lower_bound(lis,lis+size,t)-lis;
            lis[p]=t; size+=p==size; total++;
        }
        penalty[line][code]=2*(total-size);
    }
}
inline int conflicts(int line) {
    int i=line<4?4*line:line-4, stride=line<4?1:4;
    return penalty[line][board[i]|board[i+stride]<<4|board[i+stride*2]<<8|board[i+stride*3]<<12];
}
#include "patterns.h"
bool search(int hole,int prev,int depth,int h) {
    if(depth+h>limitDepth) return false;
    if(h==0){ best=depth; path[depth]=0; return true; }
    if(expanded>=cap) return false;
    expanded++;
    for(int k=0;nbr[hole][k]>=0;k++){
        int next=nbr[hole][k];
        if(next==prev) continue;
        int t=board[next];
        int h2=h+dist[t][hole]-dist[t][next];
        // Only a tile entering or leaving its own goal line can change its ordering.
        int line=-1;
        if(version==1) {
            if(hole/4==next/4 && (hole%4==t%4 || next%4==t%4)) line=4+t%4;
            if(hole%4==next%4 && (hole/4==t/4 || next/4==t/4)) line=t/4;
            if(line>=0) h2-=conflicts(line);
        }
        board[hole]=t; board[next]=0; loc[t]=hole;
        if(line>=0) h2+=conflicts(line);
        if(version>=2) h2=toggleAll(t,hole^next);
        bool ok=search(next,hole,depth+1,h2);
        if(version>=2) toggleAll(t,hole^next);
        board[next]=t; board[hole]=0; loc[t]=next;
        if(ok) { path[depth]=dirs[hole][next]; return true; }
        if(expanded>=cap) return false;
    }
    return false;
}
int main(int argc,char** argv){
    if(argc<3) return 1;
    version=atoi(argv[1]); cap=atoll(argv[2]);
    init();
    banks=clamp(version-1,0,P);
    initialize();
    while(cin>>board[0]){
        for(int i=1;i<16;i++) cin>>board[i];
        for(int i=0;i<16;i++) loc[board[i]]=i;
        expanded=0;best=-1;
        int h=0;
        for(int i=1;i<16;i++) h+=dist[i][loc[i]];
        if(argc==4 && string(argv[3])=="--scores"){
            cout<<h;
            for(int j=0;j<8;j++) h+=conflicts(j);
            cout<<" "<<h<<" "<<setupBoard();
            for(int k=0;k<2*banks;k++) cout<<" "<<maps[k].sum;
            cout<<endl;
            continue;
        }
        if(version==1) for(int j=0;j<8;j++) h+=conflicts(j);
        if(version>=2) h=setupBoard();
        auto start=chrono::steady_clock::now();
        for(limitDepth=h;limitDepth<=80;limitDepth+=2){
            if(search(loc[0],-1,0,h)||expanded>=cap) break;
        }
        auto ms=chrono::duration<double,milli>(chrono::steady_clock::now()-start).count();
        cout<<(best<0?"-":path)<<" "<<expanded<<" "<<limitDepth<<" "<<ms<<endl;
    }
}
