"""Aggregate complementarity, regime support, reachability and trade matching."""
import json
from pathlib import Path
import numpy as np
import annual_lock5b,diagnostics5b,evaluation5b,fit_stage5b,models5b,rank_stage5b,store5b,support5b,trade5b,training5b
from registry5b import Key

def _account(root,key,fixture=None):
 if fixture is not None:
  import receipt5b
  if receipt5b._scope(root)!='synthetic':raise ValueError('fixture account forbidden in production')
  if key.inherited:return fixture.account(key)
 if key.inherited:
  p=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'cells'/f'fold{key.fold}_seed{key.seed}'/'accounts'/('X1_F_p20' if key.policy=='OP' else 'X3_F_p20')/'account.npz'
  with np.load(p,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
 folder=root/'accounts'/key.name;binding=json.loads((folder/'binding.json').read_text());v=store5b.verify_arrays(folder,'annual_account',key.name,binding)
 if v is None:raise ValueError('missing diagnostic account')
 return v
def _old_banks(root,fold,seed,t,b):
 folder=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'forecasts'/f'fold{fold}_seed{seed}';marker=json.loads((folder/'COMMIT.json').read_text());audit=json.loads((root/'receipts/legacy'/f'fold{fold}_e{seed}_OP_p20.json').read_text())
 if fit_stage5b.bytes_sha(folder/'COMMIT.json')!=audit['forecast_commit_sha256'] or fit_stage5b.bytes_sha(folder/'E.npz')!=marker['E_sha256']:raise ValueError('legacy bank source changed')
 with np.load(folder/'E.npz',allow_pickle=False) as z:
  if not np.array_equal(z['timestamp'],t) or not np.array_equal(z['B'],b):raise ValueError('legacy bank clock')
  return z['P_B1'].copy(),z['P_B3'].copy()
def _weighted_losses(y,F,w):
 if not len(y) or float(w.sum())==0:return None
 P=np.column_stack((F,np.mean(F[:,:4],axis=1),np.mean(F,axis=1),np.full(len(y),.5)));P=np.clip(P,1e-12,1-1e-12);loss=-(y[:,None]*np.log(P)+(1-y[:,None])*np.log1p(-P))
 return [float(np.sum(w*loss[:,j])/w.sum()) for j in range(9)]
def _post_at(t,clock,q):
 pos=np.searchsorted(clock,t)
 if np.any(pos>=len(clock)) or not np.array_equal(clock[pos],t):raise ValueError('posterior timestamp mismatch')
 return q[pos]
def _exit_coverage(account,clock,q,supported):
 tr=account['trades'];times=np.asarray(tr['exit'],dtype=np.int64);pos=np.searchsorted(clock,times);valid=pos<len(clock);safe=np.minimum(pos,max(len(clock)-1,0));valid &= clock[safe]==times
 vals=q[pos[valid]] if valid.any() else np.empty((0,6));r=support5b.coverage(vals,supported);r['unavailable_exit_posteriors']=int((~valid).sum());return r
def run(root,design,guard,core):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('lost resource guard')
 lock=annual_lock5b.verify(root,design,guard);canonical=json.loads((root/'numeric/CANONICAL_COMMIT.json').read_text())
 if canonical['annual_lock_sha256']!=lock['sha256'] or canonical['canonical_sha256']!=fit_stage5b.bytes_sha(root/'numeric/canonical.npz'):raise ValueError('diagnostic canonical source')
 cells=[];control={'screened_bank_minutes':0,'bank1_reachable':0,'bank1_both_directions':0,'screened_observed_hit_rows':0,'highest_volatility_hit_mass':0.,'short_supported_hit_mass':0.};score_hashes=[];rank_hashes=[]
 for fold in (1,2,3):
  qt,q,qref=core.rankings.posterior(fold);highest=qref['highest_volatility_state'];selections={w:core.rankings.run(fold,w) for w in ('short','broad')};selected=core.fits.single(fold)['single_expert'];rank_hashes.extend(fit_stage5b.bytes_sha(root/'rankings'/f'fold{fold}_{w}'/'COMMIT.json') for w in ('short','broad'))
  evidence,byseed,labels,pos,lo,end=core.scores._fold(fold);y=np.asarray(labels['outcome']);obs=np.asarray(labels['observed']);t=byseed[42][0];qE=_post_at(t,qt,q);qY=qE[pos];eligible=t+training5b.PURGE<end;common=np.ones(len(t),bool)
  for _,v in byseed.values():common &= v>=.2
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   stream=core.forecasts.run(fold,seed);b=byseed[seed][1];F=stream['experts'];S=stream['signals'];old1,old3=(core.rankings.fixture.legacy_banks(fold,seed) if core.rankings.fixture is not None else _old_banks(root,fold,seed,t,b));hit=obs&np.isin(y,(1,2));own=hit&(b[pos]>=.2);common_hit=hit&common[pos];ey=(y[own]==1).astype(np.int8);et=t[pos][own];eq=qY[own];state_support=support5b.support(et,ey,eq);eval_supported=np.array([v['supported'] for v in state_support],bool)
   subsets={'all_observed_hits':hit,'own_p20_hits':own,'common_p20_hits':common_hit};pairs={name:diagnostics5b.complementarity(S[pos][m],F[pos][m],(y[m]==1).astype(float)) for name,m in subsets.items()}
   reach={'new_price4':diagnostics5b.reachability(F[:,:4],b,eligible),'new_six':diagnostics5b.reachability(F,b,eligible),'old_B1':diagnostics5b.reachability(old1,b,eligible),'old_B3':diagnostics5b.reachability(old3,b,eligible)}
   bywindow={}
   for window,ranks in selections.items():
    flags=np.array([r['supported'] for r in ranks['new_bank']['rows']],bool);old=next(v['result'] for v in ranks['legacy_banks'] if v['seed']==seed and v['bank']=='B1');oldflags=np.array([r['supported'] for r in old['rows']],bool)
    bywindow[window]={'new':{'supported_states':np.flatnonzero(flags).tolist(),'eligible':support5b.coverage(qE[eligible],flags),'p20':support5b.coverage(qE[eligible&(b>=.2)],flags),'observed_hits':support5b.coverage(eq,flags,eval_supported)},'legacy_B1_observed_hits':support5b.coverage(eq,oldflags,eval_supported)}
    if window=='short':control['short_supported_hit_mass']+=float(eq[:,oldflags].sum())
   account={}
   for policy in models5b.POLICIES:
    k=Key(fold,seed,policy);account[policy]=_account(root,k,core.rankings.fixture);score_hashes.append(fit_stage5b.bytes_sha(root/'scores'/k.name/'COMMIT.json'))
   account['S']=account[f'E{selected}'];trade_summary={p:trade5b.summarize(t,a) for p,a in account.items()};matches={name:trade5b.compare(t,account[left],account[right]) for name,left,right in evaluation5b.CONTRASTS}
   entry_coverage={}
   for policy,a in account.items():
    entry=np.asarray(a['trades']['index'],dtype=np.int64);sub={}
    for window,ranks in selections.items():
     flags=np.array([v['supported'] for v in ranks['new_bank']['rows']],bool)
     sub[window]={'entries':support5b.coverage(qE[entry],flags),'exits_at_decision_state':support5b.coverage(qE[entry],flags),'exit_time':_exit_coverage(a,qt,q,flags)}
    entry_coverage[policy]=sub
   weights=eq[:,highest];high={'state':highest,'mass':float(weights.sum()),'upper_mass':float(weights[ey==1].sum()),'lower_mass':float(weights[ey==0].sum()),'losses_E1_to_E6_F4_F6_neutral':_weighted_losses(ey,F[pos][own],weights),'expert_active_mass':[float(weights[(S[pos][own,j]!=0)].sum()) for j in range(6)]}
   control['screened_bank_minutes']+=reach['old_B1']['p20'];control['bank1_reachable']+=reach['old_B1']['reachable'];control['bank1_both_directions']+=reach['old_B1']['both_directions'];control['screened_observed_hit_rows']+=int(own.sum());control['highest_volatility_hit_mass']+=float(weights.sum())
   cells.append({'fold':fold,'seed':seed,'selected_expert':selected,'pairs':pairs,'reachability':reach,'evaluation_state_support':state_support,'window_coverage':bywindow,'highest_volatility':high,'trade_summary':trade_summary,'matched_pairs':matches,'entry_exit_state_coverage':entry_coverage})
 if len(cells)!=9:raise ValueError('diagnostic cell count')
 expected=({'screened_bank_minutes':9,'bank1_reachable':0,'bank1_both_directions':0,'screened_observed_hit_rows':9} if core.rankings.fixture is not None else {'screened_bank_minutes':282674,'bank1_reachable':91861,'bank1_both_directions':651,'screened_observed_hit_rows':103580})
 if any(control[k]!=v for k,v in expected.items()):raise ValueError('Phase 5A positive control definitions changed: '+json.dumps({k:control[k] for k in expected},sort_keys=True))
 n=control['screened_observed_hit_rows'];control['highest_volatility_hit_mass_share']=control['highest_volatility_hit_mass']/n;control['short_supported_hit_mass_share']=control['short_supported_hit_mass']/n
 binding={'design_sha256':design,'annual_lock_sha256':lock['sha256'],'canonical_sha256':canonical['canonical_sha256'],'score_commits':score_hashes,'ranking_commits':rank_hashes};value={'status':'pass_diagnostics','cells':cells,'positive_controls':control,'limits':'Posterior mass is fractional and reachability is an assumed-flat upper bound; matched log wealth is not a Sharpe decomposition.'};folder=root/'diagnostics/aggregate';prior=store5b.verify(folder,'diagnostics','phase5b',binding)
 if prior is None:
  if guard() is not True:raise RuntimeError('lost resource guard')
  store5b.commit(folder,'diagnostics','phase5b',binding,value);prior=store5b.verify(folder,'diagnostics','phase5b',binding)
 if prior!=value:raise ValueError('diagnostics reconstruction mismatch')
 return value
