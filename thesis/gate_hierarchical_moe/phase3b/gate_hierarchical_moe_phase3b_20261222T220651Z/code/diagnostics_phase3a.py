"""Forecast-bank and routing diagnostics; inputs are frozen forecasts, never trading labels."""
import itertools
import numpy as np


def _mean(x):
 return float(np.mean(x)) if len(x) else None


def diversity(P, masks, base):
 P=np.asarray(P,dtype=float)
 if P.ndim!=2 or P.shape[1]!=4 or not np.isfinite(P).all() or ((P<0)|(P>1)).any():raise ValueError('invalid four-expert probabilities')
 rows=[]
 for subset,mask in masks.items():
  q=np.asarray(mask,dtype=bool)
  if q.shape!=(len(P),):raise ValueError('invalid subset')
  p=P[q];n=len(p)
  for i,j in itertools.combinations(range(4),2):
   x,y=p[:,i],p[:,j]; non=(x!=.5)&(y!=.5);sx=np.std(x) if n else 0;sy=np.std(y) if n else 0
   rows.append(dict(base,subset=subset,expert_left=f'E{i+1}',expert_right=f'E{j+1}',origins=n,correlation=float(np.corrcoef(x,y)[0,1]) if sx>0 and sy>0 else None,mean_abs_difference=_mean(np.abs(x-y)),non_tie=int(non.sum()),side_disagreement=int((non&(np.sign(x-.5)!=np.sign(y-.5))).sum()),opposing_threshold=int((((x>=.55)&(y<=.45))|((x<=.45)&(y>=.55))).sum()),left_ties=int((x==.5).sum()),right_ties=int((y==.5).sum()),left_constant=bool(n and np.ptp(x)==0),right_constant=bool(n and np.ptp(y)==0),duplicate=bool(np.array_equal(x,y)),mean_row_range=_mean(np.ptp(p,axis=1)),mean_between_std=_mean(np.std(p,axis=1)),both_sides=int(((p.min(axis=1)<.5)&(p.max(axis=1)>.5)).sum()) if n else 0))
 return rows


def routing(P, weights, masks, base):
 P=np.asarray(P,dtype=float);rows=[]
 for arm,w in weights.items():
  w=np.asarray(w,dtype=float)
  if w.shape==(4,):w=np.broadcast_to(w,P.shape)
  if w.shape!=P.shape or not np.isfinite(w).all() or (w<0).any() or not np.allclose(w.sum(axis=1),1,atol=1e-12,rtol=0):raise ValueError('invalid convex weights')
  for subset,mask in masks.items():
   q=np.asarray(mask,dtype=bool);v=w[q];n=len(v)
   if not n:continue
   entropy=-np.where(v>0,v*np.log(np.maximum(v,1e-300)),0).sum(axis=1);mean=v.mean(axis=0);entropy_mean=-np.where(mean>0,mean*np.log(np.maximum(mean,1e-300)),0).sum();mx=v.max(axis=1);tied=(v==mx[:,None]);credit=tied/tied.sum(axis=1)[:,None]
   for j in range(4):
    z=v[:,j];rows.append(dict(base,arm=arm,subset=subset,expert=f'E{j+1}',origins=n,mean_weight=float(mean[j]),q05=float(np.quantile(z,.05)),q25=float(np.quantile(z,.25)),median=float(np.quantile(z,.5)),q75=float(np.quantile(z,.75)),q95=float(np.quantile(z,.95)),std_weight=float(np.std(z)),fraction_over_090=float(np.mean(z>.9)),fractional_max_utilisation=float(credit[:,j].mean()),mean_effective_experts=float(np.exp(entropy).mean()),mean_max_weight=float(mx.mean()),mean_row_entropy=float(entropy.mean()),entropy_mean_weights=float(entropy_mean)))
 return rows


def influence(probabilities, masks, base):
 rows=[];n=np.asarray(probabilities['N']);call=lambda p:np.where(p>=.55,1,np.where(p<=.45,-1,0))
 for arm in ('A','K','F'):
  other=np.asarray(probabilities[arm]);
  for subset,mask in masks.items():
   q=np.asarray(mask,dtype=bool);a=call(n[q]);b=call(other[q]);r=dict(base,subset=subset,comparison='N-'+arm,origins=int(q.sum()),mean_abs_shift=_mean(np.abs(n[q]-other[q])),sign_changes=int(((n[q]-.5)*(other[q]-.5)<0).sum()),threshold_changes=int((a!=b).sum()),opposing_calls=int((a*b==-1).sum()))
   for x in (-1,0,1):
    for y in (-1,0,1):r[f'N_{x}_other_{y}']=int(((a==x)&(b==y)).sum())
   rows.append(r)
 return rows
