"""Post-lock state, complementarity, routing-room and trade summaries."""
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import annual_lock5a,expert_diagnostics5a,hmmfit5a,rank_stage5a,reachability5a,regime_diagnostics5a,trade_diagnostics5a
from keys5a import Key

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing diagnostics input '+str(p))
 return json.loads(p.read_text())
def clean(v):
 if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,np.ndarray):return clean(v.tolist())
 if isinstance(v,(float,np.floating)):return float(v) if np.isfinite(v) else None
 if isinstance(v,np.integer):return int(v)
 return v
def _ms(y):return int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000)
def _quantiles(x):
 if not len(x):return None
 return {'mean':float(np.mean(x)),'q05':float(np.quantile(x,.05)),'median':float(np.quantile(x,.5)),'q95':float(np.quantile(x,.95)),'max':float(np.max(x))}

class Diagnostics:
 def __init__(self,core):self.core=core;self.root=core.root;self.guard=core.guard
 def _inputs(self,k,E,lock):
  base=self.root.parent;p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';r=lock[k.name]
  if k.inherited and k.source=='4a':
   stem=f'fold{k.fold}_seed{k.e}';forecast=p4a/'forecasts'/stem/'E.npz';account=p4a/'cells'/stem/'accounts'/f'X1_{k.arm}_p20'/'account.npz';wn='w_X1_'+k.arm;pn='p_X1_'+k.arm
  elif k.inherited:forecast=p4b/'forecasts'/k.name/'forecast.npz';account=p4b/'accounts'/k.name/'account.npz';wn='weights';pn='p'
  else:forecast=self.root/'forecasts'/k.name/'forecast.npz';account=self.root/'accounts'/k.name/'account.npz';wn='weights';pn='p'
  if hmmfit5a.sha(account)!=r['account_sha256']:raise ValueError('account changed '+k.name)
  with np.load(forecast,allow_pickle=False) as x:t=x['timestamp'];b=x['B'];w=x[wn];p=x[pn]
  if not np.array_equal(t,E.t) or not np.array_equal(b,E.b) or not np.array_equal(np.sum(E.P*w,axis=1),p):raise ValueError('diagnostic forecast mismatch '+k.name)
  with np.load(account,allow_pickle=False) as x:a={n:x[n].copy() for n in x.files}
  return w,p,a
 def run(self):
  root=self.root;self.core._guard();design=self.core.design();locked=annual_lock5a.verify(root,design,self.guard);lock={r['key']:r for r in read(root/annual_lock5a.REL)['records']}
  if len(lock)!=108:raise ValueError('annual lock incomplete')
  clock_receipt=read(root/'receipts/hmm_clock_join.json');rawfile=root/'data/hmm_emissions.npz'
  if hmmfit5a.sha(rawfile)!=clock_receipt['output_sha256']:raise ValueError('emission clock changed')
  with np.load(rawfile,allow_pickle=False) as x:raw_t=x['timestamp'];raw=x['raw']
  for f in (1,2,3):rank_stage5a.require(self.core,f)
  states=[];banks=[];room=[];matching=[];trades=[]
  for f in (1,2,3):
   self.core._guard();qsha,qt,q=self.core.posterior(f);idx=np.searchsorted(raw_t,qt)
   if np.any(idx>=len(raw_t)) or not np.array_equal(raw_t[idx],qt):raise ValueError('state diagnostic clock mismatch')
   folder=root/'hmm'/f'fold{f}'
   with np.load(folder/'filtered.npz',allow_pickle=False) as z:reset=z['reset'].copy()
   with np.load(folder/'selected.npz',allow_pickle=False) as z:theta=tuple(z[n].copy() for n in ('pi','P','mu','var'))
   states.append(regime_diagnostics5a.summarize(f,qt,raw[idx],q,reset,theta));ranking=read(folder/'B_VALIDATION_RANKINGS.json')
   if ranking.get('status')!='pass_pre_E_rankings' or ranking.get('posterior_sha256')!=qsha:raise ValueError('pre-E ranking seal missing')
   rank_by_seed={r['upstream_seed']:r['rows'] for r in ranking['banks']}
   evals={e:self.core.parent.evaluation(self.core.prior_key(f,e,e,'X1','A')) for e in (42,43,44)};reference=evals[42].t
   if any(not np.array_equal(E.t,reference) for E in evals.values()):raise ValueError('upstream diagnostic clocks differ')
   # Recheck the annual lock immediately before opening each bounded label source.
   annual_lock5a.verify(root,design,self.guard);end=_ms(2023+f);self.core.parent._label_unchanged();labels=self.core.parent.labels(reference,_ms(2022+f),end,end);self.core.parent._label_unchanged();ts=labels['timestamp'];pos=np.searchsorted(reference,ts)
   if not np.array_equal(ts,reference[reference+600200<end]) or not np.array_equal(reference[pos],ts):raise ValueError('diagnostic label clock')
   qi=np.searchsorted(qt,ts)
   if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],ts):raise ValueError('diagnostic posterior join')
   common=np.ones(len(ts),bool)
   for E in evals.values():common &= E.b[pos]>=.20
   for e,E in evals.items():
    self.core._guard();banka=expert_diagnostics5a.summarize(ts,E.P[pos],q[qi],labels['outcome'],labels['observed'],E.b[pos],common,rank_by_seed[e]);banks.append({'fold':f,'upstream_seed':e,**banka})
    for g in (42,43,44):
     values={}
     for condition in ('X1','X1H'):
      for arm in ('A','N'):
       k=Key(f,e,g,condition,arm);values[(condition,arm)]=self._inputs(k,E,lock);trades.append({'key':k.name,**trade_diagnostics5a.summarize(E.t,values[(condition,arm)][2])})
     for arm in ('A','N'):
      w0,_,a0=values[('X1',arm)];wh,_,ah=values[('X1H',arm)];eligible=E.t+600200<end;r=reachability5a.calculate(np.ascontiguousarray(E.P[eligible]),np.ascontiguousarray(w0[eligible]),np.ascontiguousarray(wh[eligible]),np.ascontiguousarray(E.b[eligible]));reachable=int(r['reachable'].sum());changed=int(r['changed'].sum())
      room.append({'fold':f,'upstream_seed':e,'gate_seed':g,'arm':arm,'eligible':int(eligible.sum()),'p20':int(r['screen'].sum()),'reachable':reachable,'both_sides':int(r['both_sides'].sum()),'threshold_only':int(r['threshold_only'].sum()),'actual_changed':changed,'changed_over_reachable':changed/reachable if reachable else None,'spread':_quantiles(r['spread']),'total_variation':_quantiles(r['tv']),'leverage_bound':_quantiles(r['bound']),'actual_absolute_change':_quantiles(r['absolute_change'])})
      matching.append({'fold':f,'upstream_seed':e,'gate_seed':g,'comparison':'X1H_minus_X1_'+arm,**trade_diagnostics5a.compare(E.t,a0,ah)})
     for condition in ('X1','X1H'):
      a=values[(condition,'A')][2];n=values[(condition,'N')][2];matching.append({'fold':f,'upstream_seed':e,'gate_seed':g,'comparison':condition+'_N_minus_A',**trade_diagnostics5a.compare(E.t,a,n)})
   print(json.dumps({'stage':'post_lock_diagnostics','fold':f,'banks':len(banks),'matching':len(matching)}),flush=True)
  pairs=[p for b in banks for p in b['pairs']];corr=np.mean([p['forecast_correlation'] for p in pairs if p['forecast_correlation'] is not None]);dis=np.mean([p['direction_disagreement'] for p in pairs if p['direction_disagreement'] is not None])
  if len(banks)!=9 or len(pairs)!=54 or round(float(corr),4)!=.9754 or round(float(dis),4)!=.0620:raise ValueError('Phase 4B expert-diversity control mismatch '+repr((len(pairs),corr,dis)))
  if len(states)!=3 or len(room)!=54 or len(matching)!=108 or len(trades)!=108:raise ValueError('diagnostic inventory mismatch')
  result={'status':'pass_post_lock_diagnostics','design_sha256':design,'annual_lock_sha256':locked['sha256'],'counts':{'state_folds':3,'unique_banks':9,'expert_pairs':54,'routing_comparisons':54,'trade_comparisons':108,'accounts':108},'states':states,'expert_banks':banks,'routing_room':room,'trade_matching':matching,'trade_summary':trades,'predecessor_diversity_control':{'forecast_correlation_mean':float(corr),'direction_disagreement_mean':float(dis)},'limitations':'Retrospective gross outcomes, fixed fits; fold-specific states are not market-causal labels.'}
  target=root/'review/diagnostics/AGGREGATE.json';hmmfit5a._write_once(target,(json.dumps(clean(result),sort_keys=True,allow_nan=False)+'\n').encode());return {'path':str(target.relative_to(root)),'sha256':hmmfit5a.sha(target)}
