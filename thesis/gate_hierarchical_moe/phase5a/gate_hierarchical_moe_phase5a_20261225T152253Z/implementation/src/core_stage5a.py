"""Receipt-bound HMM, ranking, X1H fit, forecast and annual replay stages."""
import json
from pathlib import Path
import numpy as np
import gate_bridge5a,hmmfit5a,hmmstage5a,rank_stage5a,receipt5a,replay_bridge5a
from epoch_store5a import EpochStore

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing artifact '+str(p))
 return json.loads(p.read_text())

class Stages:
 def __init__(self,root,guard,core,library):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core;self.library=Path(library).resolve(strict=True)
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('guard lost')
 def _hmm_check(self,step,payload,root):
  self._guard();f=step.fold;folder=root/'hmm'/f'fold{f}';s=read(folder/'SELECTED.json');m=read(folder/'FILTERED.json');source=read(root/'receipts/hmm_clock_join.json');design=self.core.design()
  if s.get('status')!='selected' or s.get('fold')!=f or s.get('design_sha256')!=design or s.get('source_sha256')!=source['output_sha256'] or s.get('parameters_sha256')!=receipt5a.sha(folder/'selected.npz') or len(s.get('attempts',[]))!=3 or hmmfit5a.select(s['attempts'])['start']!=s.get('selected_start') or sorted(s.get('permutation',[]))!=list(range(6)):raise ValueError('HMM selected evidence mismatch')
  if m.get('status')!='pass_causal_filter' or m.get('fold')!=f or m.get('design_sha256')!=design or m.get('model_sha256')!=receipt5a.sha(folder/'SELECTED.json') or m.get('arrays_sha256')!=receipt5a.sha(folder/'filtered.npz'):raise ValueError('HMM filter evidence mismatch')
  with np.load(folder/'filtered.npz',allow_pickle=False) as x:
   t=x['timestamp'];q=x['q'];reset=x['reset'];scores=x['scores']
   if t.dtype!=np.int64 or not len(t) or np.any(np.diff(t)<=0) or np.any(t>=1767225600000) or q.dtype!=np.float64 or q.shape!=(len(t),6) or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or np.max(abs(q.sum(1)-1))>1e-12 or not np.array_equal(reset,np.r_[True,np.diff(t)!=60000]) or scores.shape!=(len(t),) or not np.isfinite(scores).all():raise ValueError('HMM filtered arrays')
 def hmm(self,step,prior):
  self._guard();hmmstage5a.run(self.root,step.fold,self.library,self.core.design(),self.guard,event=lambda v:print(json.dumps(v,sort_keys=True),flush=True));prefix=f'hmm/fold{step.fold}'
  receipt5a.commit(self.root,step,prior,artifacts=[prefix+'/SELECTED.json',prefix+'/selected.npz',prefix+'/FILTERED.json',prefix+'/filtered.npz'],metadata={'fold':step.fold},scientific_check=self._hmm_check)
 def _rank_check(self,step,payload,root):
  self._guard();rank_stage5a.require(self.core,step.fold)
  v=read(root/'hmm'/f'fold{step.fold}'/'B_VALIDATION_RANKINGS.json')
  if any(len(x.get('rows',[]))!=6 or x.get('scope')!='B_validation_only' for x in v['banks']):raise ValueError('incomplete pre-E rank seal')
 def rank(self,step,prior):
  rank_stage5a.run(self.core,step.fold);receipt5a.commit(self.root,step,prior,artifacts=[f'hmm/fold{step.fold}/B_VALIDATION_RANKINGS.json'],metadata={'fold':step.fold},scientific_check=self._rank_check)
 def _gate_check(self,step,payload,root):
  self._guard();k=step.key;pk,tr,E,bundle,binding,upstream=self.core.load(k);folder=root/'models'/k.name;m=read(folder/'COMMIT.json');fp=gate_bridge5a.fingerprint(k,tr['B_fit'],tr['B_validation'],design_sha256=self.core.design(),upstream_sha256=upstream)
  store=EpochStore(root,folder/'epochs',k,fp);state=store.load()
  if state is None or m.get('status')!='selected' or m.get('key')!=k.name or m.get('fingerprint')!=fp or m.get('checkpoint_head')!=store.head or m.get('checkpoint_epoch')!=store.epoch or m.get('selected_sha256')!=receipt5a.sha(folder/'selected.npz'):raise ValueError('selected gate commitment mismatch')
  with np.load(folder/'selected.npz',allow_pickle=False) as z:gate_bridge5a.restore_gate(k,{n:z[n].copy() for n in z.files})
  self.core.parent.verify_bundle(pk,bundle)
 def gate(self,step,prior):
  k=step.key;self.core.gate(k,event=lambda v:print(json.dumps(v,sort_keys=True),flush=True));receipt5a.commit(self.root,step,prior,artifacts=[f'models/{k.name}/COMMIT.json',f'models/{k.name}/selected.npz'],metadata={'key':k.name},scientific_check=self._gate_check)
 def _forecast_check(self,step,payload,root):
  self._guard();k=step.key;pk,tr,E,bundle,binding,upstream=self.core.load(k);p=root/'forecasts'/k.name;m=read(p/'COMMIT.json');cal=read(p/'calibration.json')
  if m.get('status')!='pass' or m.get('E_labels_accessed') is not False or m.get('spec',{}).get('key')!=k.name or m['spec'].get('bindings')!=binding or m['spec'].get('model_commit_sha256')!=receipt5a.sha(root/'models'/k.name/'COMMIT.json') or m.get('forecast_sha256')!=receipt5a.sha(p/'forecast.npz') or m.get('calibration_sha256')!=receipt5a.sha(p/'calibration.json') or cal.get('intercept')!=0 or not 0<cal.get('slope',0)<float('inf'):raise ValueError('forecast/calibration commitment mismatch')
  with np.load(p/'forecast.npz',allow_pickle=False) as z:
   if not np.array_equal(z['timestamp'],E.t) or not np.array_equal(z['B'],E.b) or not np.array_equal(gate_bridge5a.mix(E.P,z['weights']),z['p']) or z['joint'].shape!=(len(E.t),3) or not np.allclose(z['joint'].sum(1),1,atol=1e-12,rtol=0) or not np.array_equal(z['C_timestamp'],tr['C'].t) or not np.array_equal(z['C_y'],tr['C'].y):raise ValueError('forecast arrays mismatch')
  self.core.parent.verify_bundle(pk,bundle)
 def forecast(self,step,prior):
  k=step.key;self.core.forecast(k);receipt5a.commit(self.root,step,prior,artifacts=[f'forecasts/{k.name}/COMMIT.json',f'forecasts/{k.name}/forecast.npz',f'forecasts/{k.name}/calibration.json'],metadata={'key':k.name},scientific_check=self._forecast_check)
 def _annual_check(self,step,payload,root):
  self._guard();k=step.key;pk,tr,E,bundle,binding,upstream=self.core.load(k);folder=root/'accounts'/k.name;m=read(folder/'COMMIT.json');forecast=root/'forecasts'/k.name/'COMMIT.json'
  if m.get('status')!='pass' or m.get('pilot') is not False or m.get('spec',{}).get('key')!=k.name or m['spec'].get('design_sha256')!=self.core.design() or m['spec'].get('forecast_commit_sha256')!=receipt5a.sha(forecast) or m.get('sha256')!=receipt5a.sha(folder/'account.npz'):raise ValueError('annual account commitment mismatch')
  with np.load(folder/'account.npz',allow_pickle=False) as z:out={n:z[n].copy() for n in z.files}
  with np.load(forecast.parent/'forecast.npz',allow_pickle=False) as z:p=z['p'].copy()
  grid,identity,hashes,exact,_=self.core.parent.market(k.fold)
  if list(identity)!=m['spec']['grid_source_identity'] or hashes!=m['spec']['grid_month_hashes']:raise ValueError('bounded grid source changed')
  replay_bridge5a.validate(k,E.t,E.b,p,grid,exact,out)
 def annual(self,step,prior):
  k=step.key;self.core.annual(k);receipt5a.commit(self.root,step,prior,artifacts=[f'accounts/{k.name}/COMMIT.json',f'accounts/{k.name}/account.npz'],metadata={'key':k.name},scientific_check=self._annual_check)
 def check(self,step,prior):
  validators={'hmm':self._hmm_check,'rank':self._rank_check,'gate':self._gate_check,'forecast':self._forecast_check,'annual':self._annual_check}
  if step.op not in validators:raise ValueError('not a core stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=validators[step.op])
