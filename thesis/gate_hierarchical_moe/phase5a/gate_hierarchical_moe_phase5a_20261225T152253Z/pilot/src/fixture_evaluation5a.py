"""Synthetic-only account lock, scoring and known-answer analysis adapters."""
import json
import numpy as np
import fixture_lock5a as lock,linked5a,paired5a,receipt5a,score_stage5a
from evaluation_stage5a import Evaluation,clean,read
from keys5a import KEYS

class FixtureEvaluation(Evaluation):
 def __init__(self,root,guard,core,initial,core_stages):
  super().__init__(root,guard,core,initial,core_stages)
  if receipt5a._scope(self.root)!='synthetic':raise ValueError('synthetic evaluation forbidden in production')
 def _audit(self,k):
  from stageplan5a import Step
  if k.inherited:self.initial._inherit_check(Step('inherit',k),{},self.root)
  else:self.core_stages._annual_check(Step('annual',k),{},self.root)
  return True
 def _annual_check(self,step,payload,root):self._guard();lock.verify(root,self.core.design())
 def verify_all_annual(self,step,prior):
  self._guard();lock.write(self.root,self.core.design(),self.guard,self._audit);receipt5a.commit(self.root,step,prior,artifacts=[lock.REL],metadata={'scope':'synthetic-only'},scientific_check=self._annual_check)
 def _score_inputs(self,k):
  p=self.core.parent;pk=self.core.prior_key(k.fold,k.e,k.e,'X1',k.arm);E=p.evaluation(pk);samples={e:p.evaluation(self.core.prior_key(k.fold,e,e,'X1','A')) for e in (42,43,44)}
  if k.inherited:
   folder=self.root/'synthetic_parent/forecasts'/k.name;afolder=self.root/'synthetic_parent/accounts'/k.name;slope=1.;epoch=0
  else:
   folder=self.root/'forecasts'/k.name;afolder=self.root/'accounts'/k.name;slope=read(folder/'calibration.json')['slope'];epoch=read(self.root/'models'/k.name/'COMMIT.json')['best_epoch']
  with np.load(folder/'forecast.npz',allow_pickle=False) as z:pred={n:z[n].copy() for n in ('timestamp','B','weights','p')}
  bind={'forecast_commit_sha256':receipt5a.sha(folder/'COMMIT.json'),'account_commit_sha256':receipt5a.sha(afolder/'COMMIT.json'),'synthetic_input_sha256':receipt5a.sha(p._path(pk))}
  return E,pred,samples,slope,epoch,bind
 def _score_check(self,step,payload,root):
  evidence=lock.verify(root,self.core.design());v=read(root/'scores'/step.key.name/'score.json')
  if v.get('status')!='pass_post_account_scoring' or v.get('key')!=step.key.name or v.get('design_sha256')!=self.core.design() or v.get('annual_lock_sha256')!=evidence['sha256'] or len(v.get('prediction',[]))!=6 or len(v.get('expert_prediction',[]))!=12:raise ValueError('synthetic scoring mismatch')
 def score(self,step,prior):
  k=step.key;E,pred,samples,slope,epoch,bindings=self._score_inputs(k);p=self.core.parent
  r=score_stage5a.run(self.root,k,E,pred,slope=slope,b_by_seed=samples,best_epoch=epoch,design_sha256=self.core.design(),bindings=bindings,labels_reader=p.labels,scorer=p.scorer,guard=self.guard,lock_verify=lock.verify)
  receipt5a.commit(self.root,step,prior,artifacts=[r['path']],metadata={'scope':'synthetic-only'},scientific_check=self._score_check)
 def records(self):
  lock.verify(self.root,self.core.design());out=[]
  for k in KEYS:
   folder=self.root/('synthetic_parent/accounts' if k.inherited else 'accounts')/k.name
   with np.load(folder/'account.npz',allow_pickle=False) as z:d=z['daily'].copy();ext=z['extrema'].copy()
   out.append(linked5a.Annual(k,linked5a.DATES[linked5a.PARTS[k.fold-1]].copy(),d,ext,k.source if k.inherited else '5a'))
  return out
 def _analysis_values(self):
  daily,ext=linked5a.assemble(self.records());metrics=linked5a.economics(daily,ext);sh=metrics['sharpe'];A,N,AH,NH=(sh[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)));return daily,ext,metrics,{'DH':NH-AH,'D0':N-A,'GN':NH-N,'GA':AH-A,'I':(NH-AH)-(N-A)},paired5a.summarize(daily)
 def _analysis_check(self,step,payload,root):
  evidence=lock.verify(root,self.core.design());p=root/'analysis';m=read(p/'COMMIT.json')
  if m.get('status')!='pass' or m.get('annual_lock_sha256')!=evidence['sha256'] or m.get('results_sha256')!=receipt5a.sha(p/'RESULTS.npz') or m.get('intervals_sha256')!=receipt5a.sha(p/'intervals.json') or m.get('matrices_sha256')!=receipt5a.sha(p/'matrices.json') or m.get('counts')!={'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30}:raise ValueError('synthetic analysis commitment')
  with np.load(p/'RESULTS.npz',allow_pickle=False) as z:
   d=z['daily'];ext=z['extrema'];dates=z['dates']
   if d.shape!=(1096,3,3,2,2) or not np.array_equal(dates,linked5a.DATES) or np.any(np.std(d,axis=0)<=0):raise ValueError('synthetic daily fixture must be nonconstant')
   linked5a.economics(d,ext)
  rows=read(p/'intervals.json')
  expected={}
  for L in (7,3,14):
   rng=np.random.default_rng(20261219);count=0
   for _ in range(50):
    indices=paired5a.sample_indices(rng,L);count+=int(np.count_nonzero(np.any(np.isin(indices,[0,365,731]),axis=1)))
   expected[L]=count
  if len(rows)!=30 or any(r['estimate']!=0 or r['lower']!=0 or r['upper']!=0 or r['valid']!=expected[r['block_days']] or r['undefined']!=5000-r['valid'] or r['conditional_on_finite']!=(r['valid']!=5000) for r in rows):raise ValueError('synthetic paired known answer')
 def analysis(self,step,prior):
  # Same production writer with fixture-specific lock and registered known answer.
  import evaluation_stage5a
  original=evaluation_stage5a.annual_lock5a.verify
  try:
   evaluation_stage5a.annual_lock5a.verify=lambda root,design,guard:lock.verify(root,design)
   return super().analysis(step,prior)
  finally:evaluation_stage5a.annual_lock5a.verify=original
 def _diagnostic_check(self,step,payload,root):
  v=read(root/'review/diagnostics/AGGREGATE.json')
  if v.get('status')!='pass_post_lock_diagnostics' or v.get('scope')!='synthetic-only' or v.get('counts')!={'state_folds':3,'unique_banks':9,'expert_pairs':54,'routing_comparisons':54,'trade_comparisons':108,'accounts':108}:raise ValueError('synthetic diagnostics mismatch')
 def diagnostics(self,step,prior):
  import fixture_diagnostics5a
  result=fixture_diagnostics5a.run(self.root,self.core,lock.verify);receipt5a.commit(self.root,step,prior,artifacts=[result['path']],metadata={'scope':'synthetic-only'},scientific_check=self._diagnostic_check)
