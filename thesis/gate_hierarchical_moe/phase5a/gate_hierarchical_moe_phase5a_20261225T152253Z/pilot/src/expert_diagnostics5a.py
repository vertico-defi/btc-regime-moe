"""Pure complementarity summaries for one unique fold/upstream expert bank.

The caller must enforce the annual lock before obtaining E outcomes. No I/O,
fitting, selection or account replay occurs in this module.
"""
import numpy as np

def _corr(a,b):
 if len(a)<2 or np.ptp(a)==0 or np.ptp(b)==0:return None
 value=float(np.corrcoef(a,b)[0,1]);return value if np.isfinite(value) else None
def _loss(p,y):
 p=np.clip(p,1e-12,1-1e-12);return -(y*np.log(p)+(1-y)*np.log1p(-p))
def _mean(values,w):
 total=float(w.sum());return float(np.dot(values,w)/total) if total>0 else None

def summarize(t,P,q,y,observed,b,common,rankings):
 t,P,q,y,observed,b,common=map(np.asarray,(t,P,q,y,observed,b,common));n=len(t)
 if t.dtype!=np.int64 or t.ndim!=1 or not n or np.any(np.diff(t)<=0) or P.dtype!=np.float64 or P.shape!=(n,4) or q.dtype!=np.float64 or q.shape!=(n,6) or y.shape!=(n,) or observed.dtype!=np.bool_ or observed.shape!=(n,) or b.dtype!=np.float64 or b.shape!=(n,) or common.dtype!=np.bool_ or common.shape!=(n,) or not np.isfinite(P).all() or not np.isfinite(q).all() or not np.isfinite(b).all() or np.any((P<0)|(P>1)) or np.any((q<0)|(q>1)) or np.max(abs(q.sum(1)-1))>1e-12 or np.any((b<0)|(b>1)) or not np.isin(y[observed],[0,1,2]).all():raise ValueError('invalid expert diagnostic inputs')
 if not isinstance(rankings,list) or len(rankings)!=6 or [r.get('state') for r in rankings]!=list(range(6)):raise ValueError('six ordered pre-E ranking records required')
 hit=observed&np.isin(y,[1,2]);target=(y==1).astype(float);screens={'all':np.ones(n,bool),'own_p20':b>=.2,'all_upstream_p20':common};pairs=[];scores=[];states=[]
 for i in range(4):
  for j in range(i+1,4):
   m=hit;aa=P[m,i];bb=P[m,j];yy=target[m];count=len(aa)
   pairs.append({'expert_i':i+1,'expert_j':j+1,'hits':count,'forecast_correlation':_corr(aa,bb),'residual_correlation':_corr(yy-aa,yy-bb),'direction_disagreement':float(np.mean((aa>.5)!=(bb>.5))) if count else None,'action_disagreement':float(np.mean(np.where(aa<=.45,-1,np.where(aa>=.55,1,0))!=np.where(bb<=.45,-1,np.where(bb>=.55,1,0)))) if count else None,'ties_half_i':int(np.count_nonzero(aa==.5)),'ties_half_j':int(np.count_nonzero(bb==.5)),'mean_absolute_difference':float(np.mean(np.abs(aa-bb))) if count else None,'double_errors':int(np.count_nonzero(((aa>.5)!=yy)&((bb>.5)!=yy)))})
 for screen,screenmask in screens.items():
  mask=hit&screenmask;p=P[mask];yy=target[mask];times=t[mask];post=q[mask];equal=p.mean(axis=1);L=np.column_stack([_loss(p[:,j],yy) for j in range(4)]+[_loss(equal,yy)]+[_loss(np.delete(p,j,axis=1).mean(axis=1),yy) for j in range(4)]) if len(p) else np.empty((0,9))
  scores.append({'screen':screen,'observed_hits':len(p),'censored':int(np.count_nonzero(~observed&screenmask)),'neither':int(np.count_nonzero(observed&(y==0)&screenmask)),'expert_log_loss':[float(L[:,j].mean()) if len(p) else None for j in range(4)],'equal_log_loss':float(L[:,4].mean()) if len(p) else None,'loo_benefit':[float(np.mean(L[:,5+j]-L[:,4])) if len(p) else None for j in range(4)],'expert_brier':[float(np.mean((p[:,j]-yy)**2)) if len(p) else None for j in range(4)],'equal_brier':float(np.mean((equal-yy)**2)) if len(p) else None})
  days=times//86400000;unique,inv=np.unique(days,return_inverse=True)
  for k in range(6):
   w=post[:,k];mass=float(w.sum());sq=float(np.dot(w,w));kish=mass*mass/sq if sq>0 else 0.;upper=float(w[yy==1].sum());lower=float(w[yy==0].sum());daily=np.bincount(inv,weights=w,minlength=len(unique));active=int(np.count_nonzero(daily>=1.));supported=mass>=100 and kish>=100 and upper>=20 and lower>=20 and active>=10
   vals=[_mean(L[:,j],w) for j in range(9)];ranking=rankings[k];winner=ranking.get('selected_expert');baseline=vals[4];selected=(vals[winner-1] if ranking.get('supported') and isinstance(winner,int) and 1<=winner<=4 else baseline)
   disagree=np.any((p>.5)!=(p[:,0:1]>.5),axis=1);dw=w*disagree;db=_mean(L[:,4],dw);ds=_mean(L[:,winner-1],dw) if ranking.get('supported') and isinstance(winner,int) and 1<=winner<=4 else db
   E_order=sorted(range(4),key=lambda j:(float('inf') if vals[j] is None else vals[j],j)) if mass>0 else []
   states.append({'screen':screen,'state':k,'mass':mass,'kish':kish,'upper_mass':upper,'lower_mass':lower,'unique_days':len(unique),'active_days':active,'supported':bool(supported),'B_validation_supported':bool(ranking.get('supported')),'preselected_expert':winner if ranking.get('supported') else None,'expert_log_loss':vals[:4],'equal_log_loss':baseline,'loo_benefit':[(vals[5+j]-baseline) if vals[5+j] is not None and baseline is not None else None for j in range(4)],'preselected_minus_equal':(selected-baseline) if selected is not None and baseline is not None else None,'disagreement_mass':float(dw.sum()),'disagreement_preselected_minus_equal':(ds-db) if ds is not None and db is not None else None,'E_descriptive_ranking':[j+1 for j in E_order],'winner_stable':(bool(winner==E_order[0]+1) if supported and ranking.get('supported') and E_order else None)})
 return {'pairs':pairs,'screens':scores,'states':states,'limitations':'State IDs are fold-specific; Kish size measures weight concentration, not independence.'}
