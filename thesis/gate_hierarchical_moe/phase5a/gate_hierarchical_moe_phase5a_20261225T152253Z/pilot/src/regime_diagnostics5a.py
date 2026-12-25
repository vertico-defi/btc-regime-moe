"""Fold-specific filtered-state support, uncertainty and drift summaries."""
from datetime import datetime,timezone
import numpy as np

def _ms(y,m=1):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
def summarize(fold,t,raw,q,reset,theta):
 t=np.asarray(t);raw=np.asarray(raw);q=np.asarray(q);reset=np.asarray(reset);n=len(t)
 if fold not in (1,2,3) or t.dtype!=np.int64 or t.ndim!=1 or not n or np.any(np.diff(t)<=0) or np.any(t%60000) or t[0]<1640995200000 or t[-1]>=_ms(2023+fold) or t[-1]>=1767225600000 or raw.dtype!=np.float64 or raw.shape!=(n,2) or q.dtype!=np.float64 or q.shape!=(n,6) or reset.dtype!=np.bool_ or reset.shape!=(n,) or not np.array_equal(reset,np.r_[True,np.diff(t)!=60000]) or not np.isfinite(raw).all() or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or np.max(abs(q.sum(1)-1))>1e-12:raise ValueError('invalid filtered-state diagnostics inputs')
 pi,P,mu,var=(np.asarray(x,dtype=np.float64) for x in theta)
 if pi.shape!=(6,) or P.shape!=(6,6) or mu.shape!=(6,2) or var.shape!=(6,2) or any(not np.isfinite(x).all() for x in (pi,P,mu,var)) or np.any(var<=0):raise ValueError('invalid HMM parameters')
 A0=_ms(2022);A1=_ms(2021+fold,8);Ac=A0+(A1-A0)*85//100;B0=A1;B1=_ms(2021+fold,11);Bc=B0+(B1-B0)*85//100;E0=_ms(2022+fold);E1=_ms(2023+fold)
 blocks={'A_fit':(A0,Ac),'A_validation':(Ac,A1),'B_fit':(B0,Bc),'B_validation':(Bc,B1),'C':(B1,E0),'E':(E0,E1)};states=np.argmax(q,axis=1);entropy=-np.sum(np.where(q>0,q*np.log(np.maximum(q,1e-300)),0),axis=1);results=[]
 for name,(lo,hi) in blocks.items():
  mask=(t>=lo)&(t<hi);ix=np.flatnonzero(mask);rows=[]
  if not len(ix):raise ValueError('empty registered state block '+name)
  adjacent=ix[1:][(ix[1:]==ix[:-1]+1)&~reset[ix[1:]]];hard_counts=np.zeros((6,6),dtype=np.int64)
  if len(adjacent):np.add.at(hard_counts,(states[adjacent-1],states[adjacent]),1)
  for k in range(6):
   w=q[ix,k];mass=float(w.sum());share=mass/len(ix);hard=float(np.mean(states[ix]==k));mean=(w@raw[ix])/mass if mass>0 else np.array([np.nan,np.nan]);den=int(hard_counts[k].sum());observed=float(hard_counts[k,k]/den) if den else None
   run=[];cur=0;last=None
   for i in ix:
    if states[i]==k:
     if last is None or i!=last+1 or reset[i]:
      if cur:run.append(cur)
      cur=1
     else:cur+=1
     last=i
    elif cur:run.append(cur);cur=0;last=None
   if cur:run.append(cur)
   rows.append({'state':k,'posterior_mass':mass,'occupancy_share':share,'argmax_share':hard,'mean_raw_log_volatility':float(mean[0]) if np.isfinite(mean[0]) else None,'mean_raw_displacement':float(mean[1]) if np.isfinite(mean[1]) else None,'fitted_persistence':float(P[k,k]),'observed_argmax_persistence':observed,'run_count':len(run),'mean_run_minutes':float(np.mean(run)) if run else None,'low_A_fit_mass':bool(name=='A_fit' and share<.01),'absorbing_block':bool(hard>.95)})
  results.append({'block':name,'rows':len(ix),'reset_count':int(np.count_nonzero(reset[ix])),'mean_entropy':float(entropy[ix].mean()),'mean_effective_state_count':float(np.exp(entropy[ix]).mean()),'states':rows})
 overlap=np.empty((6,6))
 for i in range(6):
  for j in range(6):
   den=var[i]+var[j];overlap[i,j]=np.prod(np.sqrt(2*np.sqrt(var[i]*var[j])/den)*np.exp(-(mu[i]-mu[j])**2/(4*den)))
 return {'fold':fold,'blocks':results,'transition':P.tolist(),'initial':pi.tolist(),'standardized_emission_mean':mu.tolist(),'standardized_emission_variance':var.tolist(),'gaussian_bhattacharyya_overlap':overlap.tolist(),'limitations':'States are fold-specific statistical summaries; overlapping emissions and persistence do not establish causal market regimes.'}
