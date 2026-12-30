// PartialCol uses an independent set in each class throughout.
// Inserting an uncolored vertex ejects all adjacent vertices from its new class.
int partial(V& seed,int k,int limit){
    V x=seed,cnt(n*k),forbid(n*k),pool;
    ++starts;
    for(int i=0;i<n;i++){
        if(cnt[i*k+x[i]]){pool.push_back(i);x[i]=-1;}
        else for(int v:g[i])cnt[v*k+x[i]]++;
    }
    int best=pool.size();
    for(int it=1;it<=limit&&!pool.empty();++it){
        if(it%16==1&&expired())break;
        int bestp=-1,t=0,dm=n+1,to=0;
        for(int j=0;j<int(pool.size());j++){
            int i=pool[j];
            for(int c=0;c<k;c++){
                int d=cnt[i*k+c];
                if(d>dm || (forbid[i*k+c]>=it && int(pool.size())+d-1>=best))continue;
                if(d<dm){dm=d;bestp=j;to=c;t=1;}
                else if(!pick(++t)){bestp=j;to=c;}
            }
        }
        if(bestp<0){bestp=pick(pool.size());to=pick(k);}
        ++steps;
        int u=pool[bestp];pool[bestp]=pool.back();pool.pop_back();
        int until=it+1+pick(10)+int(.6*pool.size());
        x[u]=to;
        for(int i:g[u]){
            if(x[i]==to){
                for(int v:g[i])cnt[v*k+to]--;
                x[i]=-1;pool.push_back(i);forbid[i*k+to]=until;
            }
            cnt[i*k+to]++;
        }
        if(int(pool.size())<best){best=pool.size();if(!best)seed=x;}
    }
    return best;
}
