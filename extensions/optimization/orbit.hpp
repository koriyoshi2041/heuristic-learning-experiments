// A square orbit consists of its four reflections in the horizontal and vertical axes.
// Place one color, then reflect it to generate three disjoint companions.
struct Orbit{
    int s,h;

    int mark[4][16]{};

    clock_t cutoff; long long calls=0;
    int coord(int r,int c){return min(r,s-1-r)*h+min(c,s-1-c);}
    bool go(int z,int r,int cols,unsigned diag1,unsigned diag2,unsigned long long left){
        if(!(++calls%8192)&&clock()>cutoff)return false;
        if(r==s){
            if(((diag1>>(s+1))&1u)==0 || ((diag2>>(s-1))&1u)==0)return false;
            if(left==0)return true;
            return go(z+1,0,0,0,0,left);
        }
        unsigned avail=((1u<<s)-1)&~(cols|(diag1>>1)|(diag2>>r));
        if(!r)avail&=((1<<h)-1);
        if(!r)avail&=1u<<__builtin_ctzll(left); // choose the first remaining top-row orbit.
        while(avail){
            int c=__builtin_ctz(avail);unsigned b=1u<<c;avail-=b;
            auto q=1ull<<coord(r,c);
            if(!(left&q))continue;
            mark[z][r]=c;
            if(go(z,r+1,cols|b,(diag1|b<<1)<<1,diag2|(b<<r),left^q))return true;
            if(clockstop())return false;
        }
        return false;
    }
    bool clockstop(){return (calls%8192==0)&&clock()>cutoff;}
    V run(int side,clock_t end){
        s=side;h=s/2;cutoff=end;
        if(!go(0,0,0,0,0,~0ull>>(64-h*h)))return {};
        V result(s*s);
        for(int z=0;z<s/4;z++)for(int r=0;r<s;r++){
            int c=mark[z][r];
            result[r*s+c]=4*z;
            result[r*s+(s-1-c)]=4*z+1;
            result[(s-1-r)*s+c]=4*z+2;
            result[(s-1-r)*s+(s-1-c)]=4*z+3;
        }
        return result;
    }
};
