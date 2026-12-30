// Cheap subspace estimate with shift-invert applied to random right-hand sides.
// Inputs: adjacency, number of edges, heuristic size from an initial search.
extern "C" void dgetrf_(int*,int*,double*,int*,int*,int*);
extern "C" void dgetrs_(char*,int*,int*,double*,int*,int*,double*,int*,int*);
struct Signal{double dense=0,spread=1e6,peak=0;int clique=0;V witness;};
#include "refine.hpp"
Signal probe(int estimate,int r=18){
 Signal result;
 int k=min(n/3,int(estimate*1.25+.5)),info;
 double p=2.*m/n/(n-1),rho=(p*(n-1)-k+1)/(n-k);
 double lambda=k*(1-rho)-1+.02;
 vector<double>A(n*n),X(n*r),diag(n),score(n);
 for(int i=0;i<n;i++){
    for(int j=0;j<n;j++)A[i*n+j]=double(has(i,j))-rho;
    A[i*n+i]-=lambda;
 }
 V piv(n);
 dgetrf_(&n,&n,A.data(),&n,piv.data(),&info);if(info!=0)return result;
 mt19937 f(3141);for(auto& a:X)a=(f()&1)?1.:-1.;
 char N='N';dgetrs_(&N,&n,&r,A.data(),&n,piv.data(),X.data(),&n,&info);if(info)return result;
 for(int j=0;j<r;j++){
    double *v=X.data()+j*n;
    for(int b0=0;b0<j;b0++){
      double *u=X.data()+b0*n,a=0;
      for(int i=0;i<n;i++)a+=v[i]*u[i];
      for(int i=0;i<n;i++)v[i]-=a*u[i];
    }
    double len=0;for(int i=0;i<n;i++)len+=v[i]*v[i];len=sqrt(len);
    for(int i=0;i<n;i++){v[i]/=len;diag[i]+=v[i]*v[i];}
 }
 V roots(n),perm(n),degree(n);iota(roots.begin(),roots.end(),0);perm=roots;
 partial_sort(roots.begin(),roots.begin()+16,roots.end(),[&](int a,int b){return diag[a]>diag[b];});
 result.peak=diag[roots[0]]*n/r;
 for(int l=0;l<16;l++){
    fill(score.begin(),score.end(),0);
    for(int j=0;j<r;j++){
      double *z=X.data()+j*n;
      for(int i=0;i<n;i++)score[i]+=z[roots[l]]*z[i];
    }
    int lim=min(n,2*k);
    partial_sort(perm.begin(),perm.begin()+lim,perm.end(),[&](int i,int j){return score[i]>score[j];});
    for(int t=0;t<3;t++){
      V h;int sum=0;
      for(int a=0;a<lim;a++){
        int u=perm[a],cnt=0;
        for(int j=0;j<k;j++)cnt+=has(u,perm[j]);
        if(a<k)sum+=cnt;
        degree[u]=cnt+(a<k);
        bool ok=true;for(int v:h)if(!has(u,v)){ok=false;break;}
        if(ok)h.push_back(u);
      }
      result.dense=max(result.dense,double(sum)/k/(k-1));
      if(h.size()>result.clique)result.clique=h.size(),result.witness=h;
      sort(perm.begin(),perm.begin()+lim,[&](int i,int j){return degree[i]!=degree[j]?degree[i]>degree[j]:score[i]>score[j];});
    }
 }
 if(mode>=8)refine(diag,X,r,k,result);
 if(!result.witness.empty()){
   int size=result.witness.size();double mean=0,ss=0;
   vector<bool> member(n);for(int x:result.witness)member[x]=true;
   for(int i=0;i<n;i++)if(!member[i]){
     int a=0;for(int x:result.witness)a+=has(x,i);
     mean+=a;ss+=a*a;
   }
   mean/=n-size;result.spread=(ss/(n-size)-mean*mean)/(size*p*(1-p));
 }
 return result;
}
bool decide(const Signal& s,int initial){return s.spread<.70;}
