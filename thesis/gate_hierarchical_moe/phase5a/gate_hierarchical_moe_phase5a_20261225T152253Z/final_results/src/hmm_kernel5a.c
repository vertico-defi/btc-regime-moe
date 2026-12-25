/* Six-state serial float64 HMM kernels. Compile -O2 without fast-math. */
#include <math.h>
#include <stdint.h>
#include <stddef.h>

int filter5a(size_t n,const int64_t *t,const double *z,const double *pi,
             const double *P,const double *mu,const double *var,
             double *q,double *scores,unsigned char *reset,
             int has_previous,int64_t last_timestamp,const double *previous) {
 const double log2pi=1.83787706640934548356;
 for(size_t i=0;i<n;i++) {
  if((i && t[i]<=t[i-1]) || t[i]%60000 != 0) return 1;
  if(i==0 && has_previous && t[i]<=last_timestamp) return 5;
  reset[i]=(i==0 ? (!has_previous || t[i]-last_timestamp!=60000) : t[i]-t[i-1]!=60000); double u[6],max=-INFINITY,total=0;
  for(int k=0;k<6;k++) {
   double prior=pi[k]; if(!reset[i]) {const double *old=i ? q+(i-1)*6 : previous; prior=0; for(int j=0;j<6;j++) prior+=old[j]*P[j*6+k];}
   if(!(prior>0) || !isfinite(prior)) return 2;
   double ell=0; for(int d=0;d<2;d++) {double v=var[k*2+d],x=z[i*2+d]-mu[k*2+d]; if(!(v>0)||!isfinite(x))return 3; ell+=log2pi+log(v)+x*x/v;}
   u[k]=log(prior)-.5*ell; if(u[k]>max)max=u[k];
  }
  for(int k=0;k<6;k++){q[i*6+k]=exp(u[k]-max);total+=q[i*6+k];}
  if(!(total>0)||!isfinite(total))return 4;
  scores[i]=max+log(total);for(int k=0;k<6;k++)q[i*6+k]/=total;
 }
 return 0;
}

int smooth5a(size_t n,const double *q,const double *P,const unsigned char *reset,
             double *g,double *counts) {
 for(size_t i=0;i<n*6;i++)g[i]=q[i];for(int i=0;i<36;i++)counts[i]=0;
 for(size_t ii=n-1;ii>0;ii--) {
  size_t i=ii-1;if(reset[ii])continue;double pred[6]={0},total=0,joint[36];
  for(int k=0;k<6;k++)for(int j=0;j<6;j++)pred[k]+=q[i*6+j]*P[j*6+k];
  for(int j=0;j<6;j++)for(int k=0;k<6;k++) {if(!(pred[k]>0))return 1;double v=q[i*6+j]*P[j*6+k]*(g[ii*6+k]/pred[k]);joint[j*6+k]=v;total+=v;}
  if(!(total>0)||!isfinite(total))return 2;
  for(int j=0;j<6;j++){double sum=0;for(int k=0;k<6;k++){double v=joint[j*6+k]/total;sum+=v;counts[j*6+k]+=v;}g[i*6+j]=sum;}
 }
 return 0;
}
