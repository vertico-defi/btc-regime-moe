"""Synthetic-only evaluation adaptation using shared production reducers.

All artifacts derive from actual fixture account/model computations. The
separate synthetic annual lock and known-answer checks never authorize real
E-outcome access and cannot be used at the production workspace root.
"""
from pathlib import Path
import hashlib,json
import numpy as np
import fixture_annual_lock4b as lock,linked4b,paired4b,receipt4b,score_stage4b,trade_diagnostics4b
from cross_keys import Key,KEYS,CELLS,CONDITIONS,ARMS
from evaluation_stage_handlers4b import Evaluation,clean
from initial_stage_handlers4b import once,read

class FixtureEvaluation(Evaluation):
 def __init__(self,root,context,core,initial):
  super().__init__(root,context,core,initial)
  production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  if production/'tmp' not in self.root.parents or receipt4b._scope(self.root)!='synthetic':raise ValueError('isolated fixture required')
 def _annual_check(self,step,payload,root):lock.verify(root,self.core.design())
 def verify_all_annual(self,step,prior):
  self.guard();design=self.core.design();lock.write(self.root,design,guard=self.context.guard,audit_account=self._audit)
  receipt4b.commit(self.root,step,prior,artifacts=[lock.REL],metadata={'design_sha256':design,'scope':'synthetic-only'},scientific_check=self._annual_check)
 def _synthetic_score_inputs(self,k):
  p=self.core.parent;E=p.evaluation(k);samples={seed:p.evaluation(Key(k.fold,seed,seed,k.condition,k.arm)) for seed in (42,43,44)}
  if k.inherited:
   folder=p.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_');fm=p.parent/'forecasts'/k.upstream/'COMMIT.json';account=folder/'COMMIT.json'
   pred={'timestamp':E.t,'B':E.b,'weights':E.w_ref,'p':E.p_ref};slope=1.;epoch=0
  else:
   folder=self.root/'forecasts'/k.name;fm=folder/'COMMIT.json';account=self.root/'accounts'/k.name/'COMMIT.json'
   pred=self.core._prediction(k);slope=read(folder/'calibration.json')['slope'];epoch=read(self.root/'models'/k.name/'COMMIT.json')['best_epoch']
  bindings={'forecast_commit_sha256':receipt4b.sha(fm),'account_commit_sha256':receipt4b.sha(account),'synthetic_input_sha256':receipt4b.sha(p._path(k))}
  return E,pred,samples,slope,epoch,bindings
 def _calculate_score(self,k,*,readonly=False):
  design=self.core.design();E,pred,samples,slope,epoch,bindings=self._synthetic_score_inputs(k);parent=self.core.parent
  def reader(t,lo,end,e_start):
   # Read generated fixture labels only after score_stage4b has verified the
   # complete synthetic annual lock; no historical outcomes are opened.
   d=parent._load(k)
   if not np.array_equal(t,d['E_t']):raise ValueError('synthetic label clock mismatch')
   select=t+600200<end
   h=hashlib.sha256(d['E_y'].tobytes()+d['E_observed'].tobytes()).hexdigest()
   return {'timestamp':t[select],'outcome':d['E_y'][select],'observed':d['E_observed'][select],'prefix_sha256':h,'prefix_bytes':int(d['E_y'].nbytes+d['E_observed'].nbytes)}
  return score_stage4b.run(self.root,k,E,pred,slope=slope,b_by_seed=samples,best_epoch=epoch,design_sha256=design,bindings=bindings,labels_reader=reader,scorer=parent.scorer,guard=self.context.guard,lock_verify=lock.verify,readonly=readonly)
 def _score_check(self,step,payload,root):
  design=self.core.design();evidence=lock.verify(root,design);v=read(root/'scores'/step.key.name/'score.json')
  if v.get('status')!='pass_post_account_scoring' or v.get('key')!=step.key.name or v.get('design_sha256')!=design or v.get('annual_lock_sha256')!=evidence['sha256'] or len(v.get('prediction',[]))!=6 or len(v.get('expert_prediction',[]))!=12:raise ValueError('synthetic score mismatch')
 def records(self):
  lock.verify(self.root,self.core.design());items=[]
  for k in KEYS:
   if k.inherited:items.append(self.initial._inherited(k));continue
   with np.load(self.root/'accounts'/k.name/'account.npz',allow_pickle=False) as z:d=z['daily'].copy();ext=z['extrema'].copy()
   items.append(linked4b.Annual(k,linked4b.DATES[linked4b.PARTS[k.fold-1]].copy(),d,ext,'4b'))
  return items
 def _calculate_analysis(self):
  self.guard();design=self.core.design();evidence=lock.verify(self.root,design)
  return (design,evidence,*linked4b.summarize(self.records()))
 def _analysis_check(self,step,payload,root):
  design=self.core.design();evidence=lock.verify(root,design);p=root/'analysis';marker=read(p/'COMMIT.json')
  expected={'status':'pass','design_sha256':design,'annual_lock_sha256':evidence['sha256'],'results_sha256':receipt4b.sha(p/'RESULTS.npz'),'intervals_sha256':receipt4b.sha(p/'intervals.json'),'matrices_sha256':receipt4b.sha(p/'matrices.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}}
  if marker!=expected:raise ValueError('synthetic analysis commitment')
  with np.load(p/'RESULTS.npz',allow_pickle=False) as z:
   if set(z.files)!={'daily','extrema','dates'} or z['daily'].shape!=(1096,3,3,2,2) or not np.all(z['daily']==0) or not np.array_equal(z['dates'],linked4b.DATES):raise ValueError('synthetic analytical known answer')
  rows=read(p/'intervals.json')
  if len(rows)!=60 or any(r['estimate'] is not None or r['valid']!=0 or r['undefined']!=5000 for r in rows):raise ValueError('synthetic undefined interval mismatch')
  matrices=read(p/'matrices.json')
  if set(matrices)!={'D1','D2','T','N_change','A_change'} or any(np.asarray(v,dtype=object).shape!=(3,3) or np.any(np.asarray(v,dtype=object)!=None) for v in matrices.values()):raise ValueError('synthetic undefined matrix mismatch')
 def _calculate_diagnostics(self,*,readonly=False):
  from fixture_diagnostics4b import run
  return run(self.root,self.core.design(),self.core.parent,guard=self.context.guard,readonly=readonly)
 def _diagnostic_check(self,step,payload,root):
  result=self._calculate_diagnostics(readonly=True)
  if result['result']['counts']!={'accounts':108,'matching_comparisons':108}:raise ValueError('synthetic diagnostics count')
