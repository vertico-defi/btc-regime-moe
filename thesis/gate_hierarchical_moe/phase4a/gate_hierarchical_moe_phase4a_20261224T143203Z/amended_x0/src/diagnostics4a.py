"""Aggregate prediction, gate and trade diagnostics after all account commits."""
import json,os
from itertools import combinations
import numpy as np
from scipy.special import expit,logit
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from training4a import design
from training_labels4a import training_labels
from evaluation4a import _cell
from forecast_scoring4a import score
from replay_stage4a import cutoff,time_ms
from registry4a import CONDITIONS,ARMS,SCREENS,canonical

BANK={'X0':'B0','X1':'B1','X2':'B1','X3':'B3'}

def _account(fold,seed,key):
 c=canonical(*key);return ROOT/f'cells/fold{fold}_seed{seed}/accounts'/'_'.join(c)/'account.npz'

def _finite_correlation(a,b):
 if len(a)<2 or np.ptp(a)==0 or np.ptp(b)==0:return None
 v=float(np.corrcoef(a,b)[0,1]);return v if np.isfinite(v) else None

def trade_match(left,right):
 lt=left['trades'];rt=right['trades'];L={(int(x['entry']),int(x['side'])) for x in lt};R={(int(x['entry']),int(x['side'])) for x in rt}
 if len(L)!=len(lt) or len(R)!=len(rt):raise ValueError('duplicate account trade key')
 only=L-R;replacement=0
 for x in lt:
  if (int(x['entry']),int(x['side'])) not in only:continue
  i=int(x['index'])
  if not 0<=i<len(right['position']) or len(right['pending'])!=len(right['position']):raise ValueError('trade index outside comparison clock')
  replacement+=int(right['position'][i]!=0 or right['pending'][i]!=0)
 return {'common':len(L&R),'left_only':len(only),'right_only':len(R-L),'opposite':sum(1 for entry,side in L if (entry,-side) in R),'left_replacements_while_right_occupied_or_pending':replacement}

def run_cell(fold,seed):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('diagnostics requires guard')
 _,dh=design();_cell(fold,seed,dh) # All 22 canonical accounts verified before any E labels are decoded.
 root=ROOT/f'forecasts/fold{fold}_seed{seed}';marker=json.loads((root/'COMMIT.json').read_text());source=root/'E.npz';calpath=root/'calibration.json'
 if marker.get('status')!='pass' or marker['spec']['design_sha256']!=dh or sha(source)!=marker['E_sha256'] or sha(calpath)!=marker['calibration_sha256']:raise ValueError('unverified forecast or calibration')
 cal=json.loads(calpath.read_text())['records'];lo=time_ms(2022+fold);end=time_ms(2023+fold);native=cutoff(fold,seed)
 with np.load(source,allow_pickle=False) as z:
  t=z['timestamp'];b=z['B'];lab=training_labels(t,lo,end,end);pos=np.searchsorted(t,lab['timestamp'])
  if np.any(pos>=len(t)) or not np.array_equal(t[pos],lab['timestamp']):raise ValueError('scoring label join')
  y=lab['outcome'];obs=lab['observed'];hit=obs&np.isin(y,[1,2]);target=(y[hit]==1).astype(float);bb=b[pos]
  # Read only authenticated historical features after all account paths are committed.
  context_parts=[]
  for month in range(1,13):
   fp=ROOT/f'features/{2022+fold}-{month:02}.npz';fr=json.loads(fp.with_suffix('.json').read_text())
   if sha(fp)!=fr['sha256']:raise ValueError('diagnostic feature identity')
   with np.load(fp,allow_pickle=False) as feature:context_parts.append((feature['selected_timestamp'],feature[f'X_fold{fold}'][:,0],feature['L'][:,0],feature[f'h_fold{fold}'][:,-2]))
  ft,trend,imbalance,reversion=(np.concatenate([part[j] for part in context_parts]) for j in range(4))
  if not np.array_equal(ft,t):raise ValueError('diagnostic context clock mismatch')
  contexts={'trend_nonnegative':trend>=0,'trend_negative':trend<0,'imbalance_nonnegative':imbalance>=0,'imbalance_negative':imbalance<0,'reversion_active':reversion==1,'reversion_inactive':reversion==0}
  prediction=[];expert_prediction=[];reliability=[];gating=[];gate_context=[];diversity=[];trade_summary=[];accounts={}
  for cond in CONDITIONS:
   P=z['P_'+BANK[cond]]
   if P.shape!=(len(t),4) or not np.isfinite(P).all():raise ValueError('invalid expert probabilities')
   pp=P[pos][hit]
   for expert_index in range(4):
    for subset_name,threshold in (('all',None),('native',native),('p20',.2)):
     subset=None if threshold is None else bb>=threshold
     stats,_=score(bb,P[pos,expert_index],y,obs,subset=subset,cutoff=threshold)
     expert_prediction.append({'condition':cond,'expert':expert_index+1,'screen':subset_name,**stats})
   for i,j in combinations(range(4),2):
    diversity.append({'condition':cond,'expert_i':i+1,'expert_j':j+1,'observed_hits':len(target),'forecast_correlation':_finite_correlation(pp[:,i],pp[:,j]),'residual_correlation':_finite_correlation(target-pp[:,i],target-pp[:,j]),'direction_disagreement':float(np.mean((pp[:,i]>.5)!=(pp[:,j]>.5))) if len(target) else None})
   for arm in ARMS:
    ck=canonical(cond,arm,'native');p=z[f'p_{ck[0]}_{arm}'];slope=cal[cond+'|'+arm]['slope']
    adj=expit(float(slope)*logit(np.clip(p[pos],1e-12,1-1e-12)));adj[p[pos]==.5]=.5
    w=np.full((len(t),4),.25) if arm=='F' else z[f'w_{cond}_{arm}']
    if w.shape!=(len(t),4) or not np.allclose(w.sum(axis=1),1,rtol=0,atol=1e-12):raise ValueError('invalid gate weights')
    ent=-np.sum(np.where(w>0,w*np.log(np.maximum(w,1e-300)),0),axis=1)
    gating.append({'condition':cond,'arm':arm,'rows':len(t),'mean_weights':np.mean(w,axis=0).tolist(),'weight_std':np.std(w,axis=0).tolist(),'weight_q01':np.quantile(w,.01,axis=0).tolist(),'weight_q50':np.quantile(w,.50,axis=0).tolist(),'weight_q99':np.quantile(w,.99,axis=0).tolist(),'entropy_q01':float(np.quantile(ent,.01)),'entropy_q50':float(np.quantile(ent,.50)),'entropy_q99':float(np.quantile(ent,.99)),'mean_entropy':float(np.mean(ent)),'mean_effective_experts':float(np.mean(np.exp(ent))),'mean_max_weight':float(np.mean(np.max(w,axis=1))),'mean_deviation_from_uniform':float(np.mean(np.abs(w-.25)))})
    for context,cmask in contexts.items():
     count=int(cmask.sum());gate_context.append({'condition':cond,'arm':arm,'context':context,'rows':count,'mean_weights':np.mean(w[cmask],axis=0).tolist() if count else None})
    for screen in SCREENS:
     threshold=native if screen=='native' else .2;subset=bb>=threshold
     overall,_=score(bb,p[pos],y,obs,subset=None,cutoff=threshold)
     prediction.append({'condition':cond,'arm':arm,'screen':screen,'version':'breakout_all',**overall})
     for version,pred in (('raw',p[pos]),('C_adjusted',adj)):
      stats,bins=score(bb,pred,y,obs,subset=subset,cutoff=threshold)
      prediction.append({'condition':cond,'arm':arm,'screen':screen,'version':version,**stats})
      reliability.extend({'condition':cond,'arm':arm,'screen':screen,'version':version,**row} for row in bins)
     key=(cond,arm,screen);apath=_account(fold,seed,key)
     with np.load(apath,allow_pickle=False) as q:tr=q['trades'];orders=q['orders'];available=q['available'];position=q['position'];pending=q['pending'];calls=q['calls'];scheduled=q['scheduled'];ext=q['extrema']
     accounts[key]={'trades':tr,'position':position,'pending':pending,'available':available,'calls':calls}
     contributions={reason:{'trades':int(np.count_nonzero(tr['reason']==reason)),'log_wealth':float(np.log1p(tr['ret'][tr['reason']==reason]).sum())} for reason in ('hit','timeout','gap')}
     duration=float(np.sum(tr['exit']-tr['entry'])) if len(tr) else 0.
     durations=(tr['exit']-tr['entry']).astype(float);long_ms=float(durations[tr['side']==1].sum());short_ms=float(durations[tr['side']==-1].sum());period=end-lo
     if long_ms+short_ms>period:raise ValueError('account exposure exceeds calendar')
     active=scheduled&(b>=threshold);neutral=active&(p>.45)&(p<.55)
     if int(np.count_nonzero(calls))!=int(np.count_nonzero(active&~neutral)):raise ValueError('signal classification mismatch')
     trade_summary.append({'cancellations':int(orders.sum())-len(tr),'long_fills':int(np.count_nonzero(tr['side']==1)),'short_fills':int(np.count_nonzero(tr['side']==-1)),'mean_holding_seconds':float(durations.mean()/1000) if len(durations) else None,'holding_seconds_q50':float(np.quantile(durations,.5)/1000) if len(durations) else None,'holding_seconds_q99':float(np.quantile(durations,.99)/1000) if len(durations) else None,'long_exposure_fraction':long_ms/period,'short_exposure_fraction':short_ms/period,'flat_inventory_fraction':1-(long_ms+short_ms)/period,'calendar_guard_ineligible':int(np.count_nonzero(~scheduled)),'below_breakout':int(np.count_nonzero(scheduled&(b<threshold))),'neutral_direction':int(np.count_nonzero(neutral)),'condition':cond,'arm':arm,'screen':screen,'is_alias':key!=canonical(*key),'common_minutes':len(t),'breakout_passes':int(np.count_nonzero(b>=threshold)),'directional_submissions':int(np.count_nonzero(calls)),'available_minutes':int(np.count_nonzero(available)),'orders':int(np.count_nonzero(orders)),'fills':len(tr),'blocked_calls':int(np.count_nonzero((calls!=0)&~available)),'exposure_fraction':duration/(end-lo),'turnover':float(ext[4]),'exits':contributions})
  matching=[]
  for screen in SCREENS:
   for a,bcond in [(('X1','N'),('X2','N')),(('X1','A'),('X2','A')),(('X2','N'),('X2','A')),(('X3','N'),('X3','A')),(('X3','N'),('X2','N'))]:
    left=accounts[(a[0],a[1],screen)];right=accounts[(bcond[0],bcond[1],screen)]
    both=left['available']&right['available'];lc=left['calls'];rc=right['calls']
    matching.append({'left':'|'.join((*a,screen)),'right':'|'.join((*bcond,screen)),'both_available_rows':int(both.sum()),'both_available_opposite_calls':int(np.count_nonzero(both&(lc*rc==-1))),'both_available_left_only_calls':int(np.count_nonzero(both&(lc!=0)&(rc==0))),'both_available_right_only_calls':int(np.count_nonzero(both&(lc==0)&(rc!=0))),**trade_match(left,right)})
 result={'status':'pass_intermediate','fold':fold,'seed':seed,'design_sha256':dh,'cell_commit_sha256':sha(ROOT/f'cells/fold{fold}_seed{seed}/COMMIT.json'),'forecast_commit_sha256':sha(root/'COMMIT.json'),'label_prefix_sha256':lab['prefix_sha256'],'E_scored_after_account_verification':True,'observed_hits':int(hit.sum()),'prediction':prediction,'expert_prediction':expert_prediction,'reliability':reliability,'gating':gating,'gate_context':gate_context,'diversity':diversity,'trade_summary':trade_summary,'matching':matching}
 name=f'review/diagnostics/fold{fold}_seed{seed}.json';atomic(name,result)
 atomic(f'review/diagnostics/fold{fold}_seed{seed}_COMMIT.json',{'status':'pass_intermediate','fold':fold,'seed':seed,'sha256':sha(ROOT/name),'cell_commit_sha256':result['cell_commit_sha256'],'forecast_commit_sha256':result['forecast_commit_sha256'],'label_prefix_sha256':result['label_prefix_sha256']})
 return result
