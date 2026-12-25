"""Receipt-backed annual lock, E scoring, diagnostics and paired analysis.

This provider never trains models or replays annual accounts. It uses only
verified prior stage artifacts; E outcomes are opened solely by score_stage4b
immediately after the all-account lock has been revalidated.
"""
import importlib.util,json
from pathlib import Path
import numpy as np
import annual_lock4b,diagnostic_stage4b,linked4b,paired4b,receipt4b,score_stage4b
from cross_keys import Key,KEYS
from initial_stage_handlers4b import once,read
from model_stage4b import _npz,_preserve_uncommitted
from stageplan import Step

def clean(x):
 if isinstance(x,np.ndarray):return clean(x.tolist())
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float):return x if np.isfinite(x) else None
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [clean(v) for v in x]
 if x is None or isinstance(x,(str,bool,int)):return x
 raise TypeError('unsupported analysis value')

class Evaluation:
 def __init__(self,root,context,core,initial):
  self.root=Path(root).resolve(strict=True);self.context=context;self.core=core;self.initial=initial
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def _audit(self,k):
  self.guard()
  if k.inherited:self.initial._inherited(k)
  else:self.core._annual_check(Step('annual',k),{},self.root)
  return True
 def _annual_check(self,step,payload,root):
  design=self.core.design();annual_lock4b.verify(root,design)
 def verify_all_annual(self,step,prior):
  self.guard();design=self.core.design()
  annual_lock4b.write(self.root,design,guard=self.context.guard,audit_account=self._audit)
  receipt4b.commit(self.root,step,prior,artifacts=[annual_lock4b.ATTESTATION],metadata={'design_sha256':design},scientific_check=self._annual_check)
  self.core.parent.grid_cache=None
  import gc;gc.collect()
 def _scorer(self):
  parent=self.core.parent;path=parent.src/'forecast_scoring4a.py'
  if receipt4b.sha(path)!=parent.manifest['src/forecast_scoring4a.py']:raise ValueError('parent scoring source changed')
  spec=importlib.util.spec_from_file_location('phase4b_authenticated_scoring',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  return module.score
 def _labels(self,*args):
  p=self.core.parent;p._label_unchanged();out=p.labels(*args);p._label_unchanged();return out
 def _score_inputs(self,k):
  self.guard();p=self.core.parent;E=p.evaluation(k);samples={}
  for seed in (42,43,44):
   q=Key(k.fold,seed,seed,k.condition,k.arm);samples[seed]=p.evaluation(q)
  if k.inherited:
   forecast=p.parent/'forecasts'/k.upstream;fm=forecast/'COMMIT.json';f=read(fm)
   if receipt4b.sha(fm)!=p.pin(k,'forecasts') or receipt4b.sha(forecast/'calibration.json')!=f['calibration_sha256']:raise ValueError('inherited score calibration')
   cal=read(forecast/'calibration.json')['records'][k.condition+'|'+k.arm]
   marker=p.parent/'models'/k.upstream/k.condition/k.arm/'COMMIT.json';m=read(marker)
   if receipt4b.sha(marker)!=f['spec']['model_commits'][k.condition+'|'+k.arm]:raise ValueError('inherited score model')
   account=p.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_')/'COMMIT.json'
   pred={'timestamp':E.t,'B':E.b,'weights':E.w_ref,'p':E.p_ref}
  else:
   forecast=self.root/'forecasts'/k.name;fm=forecast/'COMMIT.json';f=read(fm)
   if receipt4b.sha(forecast/'calibration.json')!=f['calibration_sha256']:raise ValueError('new score calibration')
   cal=read(forecast/'calibration.json');marker=self.root/'models'/k.name/'COMMIT.json';m=read(marker)
   if receipt4b.sha(marker)!=f['spec']['model_commit_sha256']:raise ValueError('new score model')
   account=self.root/'accounts'/k.name/'COMMIT.json';pred=self.core._prediction(k)
  if cal.get('intercept')!=0:raise ValueError('invalid calibration intercept')
  bindings={'forecast_commit_sha256':receipt4b.sha(fm),'account_commit_sha256':receipt4b.sha(account),'model_commit_sha256':receipt4b.sha(marker),'calibration_sha256':receipt4b.sha(forecast/'calibration.json')}
  return E,pred,samples,cal,m,bindings
 def _calculate_score(self,k,*,readonly=False):
  design=self.core.design();E,pred,samples,cal,m,bindings=self._score_inputs(k)
  r=score_stage4b.run(self.root,k,E,pred,slope=cal['slope'],b_by_seed=samples,best_epoch=m['best_epoch'],design_sha256=design,bindings=bindings,labels_reader=self._labels,scorer=self._scorer(),guard=self.context.guard,readonly=readonly)
  if r['result']['label_prefix_sha256']!=self._expected_label_prefix(k):raise ValueError('bounded E label prefix differs from authenticated 4A diagnostics')
  return r
 def _expected_label_prefix(self,k):
  parent=self.core.parent;rel=f'review/diagnostics/fold{k.fold}_seed{k.e}.json';path=parent.parent/rel
  if receipt4b.sha(path)!=parent.science['files'][rel]:raise ValueError('parent E label reference changed')
  value=read(path)['label_prefix_sha256']
  if not isinstance(value,str) or len(value)!=64:raise ValueError('invalid E label reference')
  return value
 def _score_check(self,step,payload,root):
  self.guard();k=step.key;design=self.core.design();lock=annual_lock4b.verify(root,design)
  info=read(root/annual_lock4b.ATTESTATION);records={x['key']:x for x in info['records']}
  if len(records)!=108 or k.name not in records:raise ValueError('annual lock inventory')
  record=records[k.name];p=root/'scores'/k.name/'score.json';v=read(p);bind=v.get('bindings',{})
  if (v.get('status')!='pass_post_account_scoring' or v.get('key')!=k.name or v.get('design_sha256')!=design
      or v.get('annual_lock_verified') is not True or v.get('annual_lock_sha256')!=lock['sha256']
      or bind.get('forecast_commit_sha256')!=record['forecast_commit_sha256'] or bind.get('account_commit_sha256')!=record['account_commit_sha256']
      or v.get('label_prefix_sha256')!=self._expected_label_prefix(k) or not isinstance(v.get('label_prefix_bytes'),int) or v['label_prefix_bytes']<=0
      or len(v.get('prediction',[]))!=6 or len(v.get('expert_prediction',[]))!=12 or len(v.get('expert_diversity',[]))!=6 or len(v.get('gate_stability',[]))!=3):raise ValueError('score scientific commitment mismatch')

 def score(self,step,prior):
  r=self._calculate_score(step.key)
  receipt4b.commit(self.root,step,prior,artifacts=[r['path']],metadata={'design_sha256':self.core.design()},scientific_check=self._score_check)
 def _calculate_diagnostics(self,*,readonly=False):return diagnostic_stage4b.run(self.root,self.core.design(),guard=self.context.guard,readonly=readonly)
 def _diagnostic_check(self,step,payload,root):
  self.guard();design=self.core.design();lock=annual_lock4b.verify(root,design);v=read(root/'review/diagnostics/AGGREGATE.json')
  if v.get('status')!='pass_post_account_diagnostics' or v.get('design_sha256')!=design or v.get('annual_lock_sha256')!=lock['sha256'] or v.get('counts')!={'accounts':108,'matching_comparisons':108}:raise ValueError('diagnostic commitment mismatch')
  for name in ('trade_summary','matching_totals','fit_diagnostics'):
   if len(v.get(name,[]))!=108:raise ValueError('incomplete diagnostic '+name)
  for row in v['matching_totals']:
   c,o,l,r=(row[x] for x in ('common_same','opposite','left_only','right_only'))
   if any(type(x) is not int or x<0 for x in (c,o,l,r)) or row['left_entries']!=c+o+l or row['right_entries']!=c+o+r:raise ValueError('diagnostic matching conservation')
  if not all(v.get(x) for x in ('gate_stability','reliability','expert_diversity','prediction_summary','feature_support','fixed_benchmark')):raise ValueError('missing diagnostic tables')

 def diagnostics(self,step,prior):
  r=self._calculate_diagnostics()
  receipt4b.commit(self.root,step,prior,artifacts=[r['path']],metadata={'design_sha256':self.core.design()},scientific_check=self._diagnostic_check)
 def records(self):
  design=self.core.design();annual_lock4b.verify(self.root,design);items=[]
  for k in KEYS:
   if k.inherited:items.append(self.initial._inherited(k));continue
   folder=self.root/'accounts'/k.name
   with np.load(folder/'account.npz',allow_pickle=False) as z:daily=z['daily'].copy();ext=z['extrema'].copy()
   items.append(linked4b.Annual(k,linked4b.DATES[linked4b.PARTS[k.fold-1]].copy(),daily,ext,'4b'))
  return items
 def _calculate_analysis(self):
  self.guard();design=self.core.design();lock=annual_lock4b.verify(self.root,design)
  daily,ext,metrics,matrices,intervals=linked4b.analyze(self.records())
  return design,lock,daily,ext,metrics,matrices,intervals
 def _analysis_check(self,step,payload,root):
  self.guard();design=self.core.design();lock=annual_lock4b.verify(root,design);p=root/'analysis';marker=read(p/'COMMIT.json')
  expected={'status':'pass','design_sha256':design,'annual_lock_sha256':lock['sha256'],'results_sha256':receipt4b.sha(p/'RESULTS.npz'),'intervals_sha256':receipt4b.sha(p/'intervals.json'),'matrices_sha256':receipt4b.sha(p/'matrices.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}}
  if marker!=expected:raise ValueError('analysis commitment mismatch')
  with np.load(p/'RESULTS.npz',allow_pickle=False) as z:
   if set(z.files)!={'daily','extrema','dates'}:raise ValueError('analysis array inventory')
   daily=z['daily'];ext=z['extrema'];dates=z['dates']
  if daily.dtype!=np.float64 or daily.shape!=(1096,3,3,2,2) or not np.isfinite(daily).all() or ext.dtype!=np.float64 or ext.shape!=(3,3,3,2,2,5) or not np.isfinite(ext).all() or not np.array_equal(dates,linked4b.DATES):raise ValueError('analysis arrays mismatch')
  measures=linked4b.economics(daily,ext);sh=measures['sharpe'];d1=sh[:,:,0,1]-sh[:,:,0,0];d2=sh[:,:,1,1]-sh[:,:,1,0]
  matrices={'D1':d1,'D2':d2,'T':d2-d1,'N_change':sh[:,:,1,1]-sh[:,:,0,1],'A_change':sh[:,:,1,0]-sh[:,:,0,0]}
  if read(p/'matrices.json')!=clean(matrices):raise ValueError('analysis matrix mismatch')
  rows=read(p/'intervals.json');lookup={(r['contrast'],r['block_days']):r for r in rows}
  if len(rows)!=60 or len(lookup)!=60 or set(lookup)!={(n,L) for n in paired4b.NAMES for L in (7,3,14)}:raise ValueError('analysis interval registry')
  point=paired4b.contrast(sh)
  for j,name in enumerate(paired4b.NAMES):
   for L in (7,3,14):
    row=lookup[name,L];estimate=float(point[j]) if np.isfinite(point[j]) else None
    if row['estimate']!=estimate or not isinstance(row['valid'],int) or row['valid']<0 or row['valid']>5000 or row['undefined']!=5000-row['valid'] or row['conditional_on_finite']!=(row['valid']!=5000):raise ValueError('analysis interval point/count mismatch')
    if row['valid'] and (row['lower'] is None or row['upper'] is None or row['lower']>row['upper']):raise ValueError('invalid interval endpoints')
    if not row['valid'] and (row['lower'] is not None or row['upper'] is not None):raise ValueError('undefined interval endpoints')
    if name=='T_diag':linked4b.check_reference(row['estimate'],L,row['lower'],row['upper'],row['valid'])
 def analysis(self,step,prior):
  design,lock,daily,ext,metrics,matrices,intervals=self._calculate_analysis();p=self.root/'analysis';p.mkdir(mode=0o700,parents=True,exist_ok=True)
  result=p/'RESULTS.npz';ip=p/'intervals.json';mp=p/'matrices.json';commit=p/'COMMIT.json'
  if not commit.exists():
   _preserve_uncommitted(result,ip,mp);_npz(result,{'daily':daily,'extrema':ext,'dates':linked4b.DATES});once(ip,clean(intervals));once(mp,clean(matrices))
   once(commit,{'status':'pass','design_sha256':design,'annual_lock_sha256':lock['sha256'],'results_sha256':receipt4b.sha(result),'intervals_sha256':receipt4b.sha(ip),'matrices_sha256':receipt4b.sha(mp),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}})
  artifacts=[str((p/n).relative_to(self.root)) for n in ('RESULTS.npz','intervals.json','matrices.json','COMMIT.json')]
  receipt4b.commit(self.root,step,prior,artifacts=artifacts,metadata={'design_sha256':design},scientific_check=self._analysis_check)
 def check(self,step,prior):
  validators={'verify_all_annual':self._annual_check,'score':self._score_check,'diagnostics':self._diagnostic_check,'analysis':self._analysis_check}
  if step.op not in validators:raise ValueError('not an evaluation stage '+step.op)
  return receipt4b.read_verified(self.root,step,prior,scientific_check=validators[step.op])

OPS=frozenset(('verify_all_annual','score','diagnostics','analysis'))
def build(root,context,core):
 handler=Evaluation(root,context,core,context.initial)
 context.evaluation=handler
 return {name:getattr(handler,name) for name in OPS},handler.check
