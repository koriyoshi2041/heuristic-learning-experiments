// Disjoint patterns. Charge one only when a tile in the tracked group moves.
// A free move of the blank past untracked tiles costs zero: flood reachable
// cells first, then enqueue each reachable unit-cost edge for the next layer.
constexpr int P=3, SZ=1<<20;
constexpr int groups[P][3][5]={
    {{1,2,3,6,7},{4,5,8,9,12},{10,11,13,14,15}},
    {{1,2,3,4,5},{8,9,12,13,14},{6,7,10,11,15}},
    {{1,4,5,6,9},{2,3,7,10,11},{8,12,13,14,15}}
};
Byte costs[3*P][SZ];
inline unsigned around(unsigned m) {
    return (((m&0x7777)<<1)|((m&0xeeee)>>1)|(m<<4)|(m>>4))&65535;
}
void fillCosts(int id,const int *tiles) {
    auto *table=costs[id];
    fill(table,table+SZ,255);
    vector<uint16_t> visited(SZ,0);
    vector<Key> q,nq;
    Key start=0;
    for(int i=0;i<5;i++) start|=tiles[i]<<(4*i);
    q.push_back(start);
    for(int d=0;q.size();d++){
        for(Key packed:q) {
            Key s=packed&(SZ-1);
            int z=packed>>20;
            unsigned mask=1u<<z;
            if(visited[s]&mask) continue;
            unsigned occupied=0;
            for(int i=0;i<20;i+=4) occupied|=1u<<((s>>i)&15);
            for(;;){
                unsigned ext=mask | (around(mask)&~occupied);
                if(ext==mask) break;
                mask=ext;
            }
            visited[s]|=mask;
            if(table[s]==255) table[s]=d;
            for(int i=0;i<20;i+=4){
                unsigned v=(s>>i)&15,reach=mask&adjacency[v];
                while(reach){
                    unsigned dest=__builtin_ctz(reach);
                    reach&=reach-1;
                    Key next=s^((v^dest)<<i);
                    if(!(visited[next]>>v&1)) nq.push_back((v<<20)|next);
                }
            }
        }
        q.swap(nq);nq.clear();
    }
}
inline int transpose(int x){return ((x&3)<<2)|(x>>2);}
struct Block {
    Byte *table;
    Key key;
    int offset;
};
struct Group {
    int sum;
    Block forTile[16];
    Key states[3];
    void setup(int b,bool flip) {
        sum=0;
        for(int g=0;g<3;g++) {
            states[g]=0;
            for(int i=0;i<5;i++){
                int t=groups[b][g][i];
                if(flip) t=transpose(t);
                forTile[t]={costs[3*b+g],(Key)g,4*i};
                int p=loc[t];
                states[g]|=(flip?transpose(p):p)<<(4*i);
            }
            sum+=costs[3*b+g][states[g]];
        }
    }
    void toggle(int t,int delta){
        auto &e=forTile[t];
        Key &s=states[e.key], n=s^(delta<<e.offset);
        sum+=e.table[n]-e.table[s];s=n;
    }
};
Group maps[2*P];
int banks;
void initialize(){
    for(int i=0;i<banks;i++)
        for(int j=0;j<3;j++) fillCosts(3*i+j,groups[i][j]);
}
int setupBoard(){
    int h=0;
    for(int k=0;k<2*banks;k++){
        maps[k].setup(k/2,k%2);h=max(h,maps[k].sum);
    }
    return h;
}
inline int toggleAll(int t,int delta) {
    int h=0;
    for(int i=0;i<2*banks;i+=2) {
        maps[i].toggle(t,delta);
        maps[i+1].toggle(t,transpose(delta));
        h=max({h,maps[i].sum,maps[i+1].sum});
    }
    return h;
}
