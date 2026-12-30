// Symmetric eigendecomposition in the platform LAPACK library.
extern "C" void dsyevd_(char*,char*,int*,double*,int*,double*,double*,int*,int*,int*,int*);
int spectral_best=0;
long spectral_us=0;
void bands(int estimate){
    double p=double(2*m)/n/(n-1);
    // If a clique has roughly the average degree, each member needs fewer external edges.
    int guess=min(n/2,int(estimate*1.25+.5));
    double rho=(p*(n-1)-guess+1)/(n-guess);
    vector<double> a(n*n),w(n),work(2*n*n+8*n+1);V iw(6*n+8);
    for(int i=0;i<n;i++)for(int j=0;j<n;j++)a[i*n+j]=int(has(i,j))-rho;
    int l=work.size(),li=iw.size(),err;
    char vec='V',low='L';
    dsyevd_(&vec,&low,&n,a.data(),&n,w.data(),work.data(),&l,iw.data(),&li,&err);
    assert(err==0);
    vector<double> diag(n),s(n);
    V id(n),roots(n),perm(n),inner(n);iota(id.begin(),id.end(),0);
    for(int width : {20,40,10,5}){
        for(int j=0;j<=20;j++){
            if(endtime())return;
            double lambda=guess*(1-rho)-1+((j%2)?-1:1)*((j+1)/2)*.5;
            int k=round((lambda+1)/(1-rho));if(k<estimate || k>2*estimate)continue;
            int c=lower_bound(w.begin(),w.end(),lambda)-w.begin();
            int b=max(0,min(n-width,c-width/2));
            fill(diag.begin(),diag.end(),0);
            for(int t=b;t<b+width;t++)for(int i=0;i<n;i++)diag[i]+=a[t*n+i]*a[t*n+i];
            roots=id;
            partial_sort(roots.begin(),roots.begin()+32,roots.end(),[&](int i,int j){return diag[i]>diag[j];});
            for(int r=0;r<32;r++){
                int h=roots[r];
                fill(s.begin(),s.end(),0);
                for(int t=b;t<b+width;t++){
                    const double* v=a.data()+t*n;
                    double f=v[h];
                    for(int i=0;i<n;i++)s[i]+=f*v[i];
                }
                perm=id;
                auto cmp=[&](int i,int j){return s[i]>s[j];};
                int lim=min(n,2*k);
                nth_element(perm.begin(),perm.begin()+lim,perm.end(),cmp);
                sort(perm.begin(),perm.begin()+lim,cmp);
                auto greedy=[&](){
                    q.clear();runs++;
                    for(int j=0;j<lim;j++){
                        int u=perm[j];bool ok=true;for(int i:q)if(!has(u,i)){ok=false;break;}
                        if(ok)push(u);
                    }
                    spectral_best=max(spectral_best,int(q.size()));
                };
                greedy();
                if(int(q.size())<k*2/3)continue;
                // Purify the top k using their pairwise adjacency, retaining projection order for ties.
                for(int z=0;z<2;z++){
                    for(int j=0;j<lim;j++){
                        int u=perm[j],score=0;
                        for(int l=0;l<k;l++)score+=has(u,perm[l])||u==perm[l];
                        inner[u]=score;
                    }
                    sort(perm.begin(),perm.begin()+lim,[&](int i,int j){return inner[i]!=inner[j]?inner[i]>inner[j]:cmp(i,j);});
                    greedy();
                }
            }
        }
    }
}
