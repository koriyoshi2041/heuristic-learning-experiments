// Approximate the projection onto a sparse indicator, using only the probed basis.
// Seed projections in parallel, then keep only their largest positive coordinates.
extern "C" void dgemm_(char*,char*,int*,int*,int*,double*,double*,int*,double*,int*,double*,double*,int*);
void extend(V &candidate,const double *v){
 W pool[B];fill(pool,pool+b,~0ull);if(n%64)pool[b-1]=(1ull<<(n%64))-1;
 for(int x:candidate)for(int i=0;i<b;i++)pool[i]&=edge[x][i];
 while(true){
  int u=-1;
  each(pool,[&](int x){if(u<0||v[x]>v[u])u=x;});
  if(u<0)return;
  candidate.push_back(u);
  for(int i=0;i<b;i++)pool[i]&=edge[u][i];
 }
}
void refine(const vector<double>& diag,vector<double>& X,int r,int k,Signal& result){
 int M=min(n,64);V id(n);iota(id.begin(),id.end(),0);
 partial_sort(id.begin(),id.begin()+M,id.end(),[&](int i,int j){return diag[i]>diag[j];});
 vector<double> Y(M*n),Z(r*M);
 for(int h=0;h<M;h++)Y[h*n+id[h]]=1;
 char N='N',T='T';double a=1,b=0;
 V rank(n),degree(n);iota(rank.begin(),rank.end(),0);
 for(int it=0;it<7;it++){
  dgemm_(&T,&N,&r,&M,&n,&a,X.data(),&n,Y.data(),&n,&b,Z.data(),&r);
  dgemm_(&N,&N,&n,&M,&r,&a,X.data(),&n,Z.data(),&r,&b,Y.data(),&n);
  for(int h=0;h<M;h++){
   double *v=Y.data()+h*n;
   int m=min(n-1,2*k);
   auto cmp=[&](int i,int j){return v[i]>v[j];};
   nth_element(rank.begin(),rank.begin()+m,rank.end(),cmp);
   sort(rank.begin(),rank.begin()+m,cmp);
   if(it==0||it==2||it==6){
    V tmp(rank.begin(),rank.begin()+m);
    for(int s=0;s<3;s++){
     V candidate;
     for(int u:tmp){
       bool ok=true;for(int x:candidate)if(!has(u,x)){ok=false;break;}
       if(ok)candidate.push_back(u);
     }
     if(mode>=11 && candidate.size()>=k/2)extend(candidate,v);
     if(candidate.size()>result.clique)result.clique=candidate.size(),result.witness=candidate;
     if(s==2)break;
     for(int i:tmp){
      int z=0;for(int j=0;j<k;j++)z+=has(i,tmp[j])||i==tmp[j];degree[i]=z;
     }
     sort(tmp.begin(),tmp.end(),[&](int i,int j){return degree[i]==degree[j]?cmp(i,j):degree[i]>degree[j];});
    }
   }
   if(mode==9||mode==12||h%2==0){
    for(int j=0;j<k;j++)v[rank[j]]=1;
    for(int j=k;j<n;j++)v[rank[j]]=0;
   }else{
    double cut=v[rank[k]]*.8;
    for(int j=0;j<n;j++)v[j]=max(0.,v[j]-cut);
   }
  }
 }
}
