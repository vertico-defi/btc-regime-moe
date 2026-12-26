"""Pure complementarity and action-reachability diagnostics on locked arrays."""
import itertools
import numpy as np

def _score(p,y):
 if not len(y):return None
 p=np.clip(p,1e-12,1-1e-12);return float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p)))
def _corr(a,b):
 if len(a)<2 or np.std(a)==0 or np.std(b)==0:return None
 v=float(np.corrcoef(a,b)[0,1]);return v if np.isfinite(v) else None
def _action(p):return np.where(p<=.45,-1,np.where(p>=.55,1,0))
def complementarity(signals,F,y):
 S=np.asarray(signals,dtype=np.float64);F=np.asarray(F,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if S.ndim!=2 or S.shape[1]!=6 or F.shape!=S.shape or y.shape!=(len(S),) or not all(np.isfinite(v).all() for v in (S,F,y)) or np.any((F<0)|(F>1)) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid complementarity data')
 active=S!=0.;pairs=[];n=len(y)
 for i,j in itertools.combinations(range(6),2):
  both=active[:,i]&active[:,j];pi=F[:,i];pj=F[:,j];di=pi>.5;dj=pj>.5;wrongi=(pi!=.5)&(di!=y.astype(bool));wrongj=(pj!=.5)&(dj!=y.astype(bool));mask=both
  pairs.append({'expert_i':i+1,'expert_j':j+1,'rows':n,'active_i':int(active[:,i].sum()),'active_j':int(active[:,j].sum()),'both_active':int(both.sum()),'both_neutral':int((~active[:,i]&~active[:,j]).sum()),'forecast_correlation':_corr(pi,pj),'residual_correlation':_corr(y-pi,y-pj),'direction_disagreement':float(np.mean(di!=dj)) if n else None,'action_disagreement':float(np.mean(_action(pi)!=_action(pj))) if n else None,'simultaneous_errors':int((wrongi&wrongj).sum()),'both_active_forecast_correlation':_corr(pi[mask],pj[mask]),'both_active_direction_disagreement':float(np.mean(di[mask]!=dj[mask])) if mask.any() else None,'both_active_action_disagreement':float(np.mean(_action(pi[mask])!=_action(pj[mask]))) if mask.any() else None,'ties_i':int((pi==.5).sum()),'ties_j':int((pj==.5).sum())})
 equal=F.mean(axis=1);base=_score(equal,y);loo=[]
 for j in range(6):
  without=np.delete(F,j,axis=1).mean(axis=1);neutral=(F.sum(axis=1)-F[:,j]+.5)/6.;drop=_score(without,y);replace=_score(neutral,y)
  loo.append({'expert':j+1,'full_loss':base,'drop_renormalized_loss':drop,'replace_neutral_loss':replace,'drop_minus_full':None if base is None else drop-base,'neutral_minus_full':None if base is None else replace-base})
 return {'rows':n,'all_neutral':int(np.count_nonzero(~active.any(axis=1))),'pairs':pairs,'leave_one_out':loo}
def reachability(F,b,eligible):
 F=np.asarray(F,dtype=np.float64);b=np.asarray(b,dtype=np.float64);eligible=np.asarray(eligible)
 if F.ndim!=2 or F.shape[1] not in (4,6) or b.shape!=(len(F),) or eligible.shape!=(len(F),) or eligible.dtype!=np.bool_ or not np.isfinite(F).all() or not np.isfinite(b).all() or np.any((F<0)|(F>1)|(b[:,None]<0)|(b[:,None]>1)):raise ValueError('invalid reachability inputs')
 lo=F.min(axis=1);hi=F.max(axis=1);screen=eligible&(b>=.2);closed=screen&(((lo<=.45)&(hi>.45))|((lo<.55)&(hi>=.55)));opened=screen&(((lo<.45)&(hi>.45))|((lo<.55)&(hi>.55)));both=screen&(lo<=.45)&(hi>=.55)
 return {'eligible':int(eligible.sum()),'p20':int(screen.sum()),'reachable':int(closed.sum()),'both_directions':int(both.sum()),'threshold_only':int((closed&~opened).sum())}
