// Recognize square queen attacks after random relabeling, by individualizing corners.
V layout(int s){
    if(s<5||n!=s*s)return {};
    int m=0;V a;
    for(int i=0;i<n;i++){
        m+=g[i].size();
        int cnt=0;for(int j:g[i])cnt+=int(g[j].size())==3*(s-1);
        if(cnt==2*s-1)a.push_back(i);
    }
    if(a.size()!=4||m!=2*s*(s-1)*(5*s-1)/3)return {};
    Graph h(n);V b{0,s-1,n-s,n-1};
    for(int i=0;i<n;i++)for(int j=0;j<n;j++)if(i!=j){
        int r=abs(i/s-j/s),c=abs(i%s-j%s);
        if(!r||!c||r==c)h[i].push_back(j);
    }
    do{
        V x(n),y(n);for(int i=0;i<4;i++)x[a[i]]=y[b[i]]=i+1;
        for(int it=0;it<3;it++){
            map<V,int> ids;
            auto refine=[&](const Graph& t,V& z){
                V w(n);
                for(int i=0;i<n;i++){
                    V k{z[i]};for(int j:t[i])k.push_back(z[j]);
                    sort(k.begin()+1,k.end());
                    w[i]=ids.emplace(k,ids.size()).first->second;
                }
                z.swap(w);
            };
            refine(g,x);refine(h,y);
            V cx=x,cy=y;sort(cx.begin(),cx.end());sort(cy.begin(),cy.end());
            if(cx!=cy)break;
            if(int(ids.size())==n){
                V inv(n),p(n);
                for(int i=0;i<n;i++)inv[x[i]]=i;
                for(int i=0;i<n;i++)p[i]=inv[y[i]];
                bool ok=true;
                for(int i=0;i<n;i++)for(int j:h[i])if(!binary_search(g[p[i]].begin(),g[p[i]].end(),p[j]))ok=false;
                if(ok)return p;
                break;
            }
        }
    }while(next_permutation(a.begin()+1,a.end()));
    return {};
}
#include "orbit.hpp"
int board(V& best){
    int s=int(sqrt(n)); V p=layout(s);
    if(p.empty())return 2;
    // On a toroidal board each row shifts by two; trim a larger board if necessary.
    for(int k=s;k<colors(best);k++){
        V z(n);for(int i=0;i<n;i++)z[p[i]]=(i%s+2*(i/s))%k;
        if(legal(z)){best=z;break;}
    }
    int q=(s+3)/4*4;
    if(q<=16 && colors(best)>q && mode>=3){
        Orbit o;V z=o.run(q,t0+(tmax-t0)*3/4);
        if(!z.empty()){
            for(int i=0;i<n;i++)best[p[i]]=z[(i/s)*q+i%s];
            assert(legal(best));
        }
    }
    return s;
}
