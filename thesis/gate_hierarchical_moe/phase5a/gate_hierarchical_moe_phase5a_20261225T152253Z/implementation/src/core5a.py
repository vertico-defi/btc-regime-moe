"""Connected X1H input, fit, forecast and replay adapters; no scheduler."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import account5a,forecast5a,gatefit5a,hmmfit5a,join5a

class Core:
 def __init__(self,root,guard,*,fixture_parent=None):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.src=self.root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z/phase4b_runner/src'
  if guard() is not True:raise RuntimeError('core requires guarded worker')
  sys.path.insert(0,str(self.src))
  try:
   import context4b
   from cross_keys import Key as PriorKey
   self.prior_key=PriorKey
   if fixture_parent is None:self.parent=context4b.Parent(self.root,guard)
   else:
    import receipt5a
    production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z'
    if production/'tmp' not in self.root.parents or receipt5a._scope(self.root)!='synthetic':raise ValueError('fixture parent is forbidden in production')
    self.parent=fixture_parent
  finally:sys.path.remove(str(self.src))
  self._posterior=None
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('guard lost')
 def design(self):
  self._guard();p=self.root/'DESIGN_FROZEN.json';d=json.loads(p.read_text())
  if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True:raise ValueError('full design freeze required')
  return hmmfit5a.sha(p)
 def posterior(self,fold):
  self._guard();folder=self.root/'hmm'/f'fold{fold}';marker=folder/'FILTERED.json';m=json.loads(marker.read_text());path=folder/'filtered.npz'
  if marker.is_symlink() or m.get('status')!='pass_causal_filter' or m.get('fold')!=fold or m.get('design_sha256')!=self.design() or hmmfit5a.sha(path)!=m.get('arrays_sha256') or hmmfit5a.sha(folder/'SELECTED.json')!=m.get('model_sha256'):raise ValueError('unverified causal posterior')
  digest=hmmfit5a.sha(marker)
  if self._posterior is None or self._posterior[0]!=digest:
   with np.load(path,allow_pickle=False) as x:t=x['timestamp'].copy();q=x['q'].copy()
   self._posterior=(digest,t,q)
  return self._posterior
 def load(self,key):
  self._guard()
  if key.condition!='X1H' or key.inherited:raise ValueError('new X1H key required')
  pk=self.prior_key(key.fold,key.e,key.e,'X1',key.arm);tr,upstream,bundle=self.parent.training(pk);E=self.parent.evaluation(pk);qsha,t,q=self.posterior(key.fold)
  train=join5a.training(tr,t,q);evaluation=join5a.evaluation(E,t,q)
  binding={'parent_bundle_sha256':upstream,'posterior_commit_sha256':qsha,'clock_sha256':hmmfit5a.array_sha(t)}
  upstream_sha=hashlib.sha256(json.dumps(binding,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  return pk,train,evaluation,bundle,binding,upstream_sha
 def gate(self,key,event=lambda v:None):
  pk,tr,E,bundle,binding,upstream=self.load(key);self.parent.verify_bundle(pk,bundle)
  result=gatefit5a.fit(self.root,key,tr,self.design(),upstream,self.guard,event);self.parent.verify_bundle(pk,bundle);return result
 def forecast(self,key):
  pk,tr,E,bundle,binding,upstream=self.load(key);self.parent.verify_bundle(pk,bundle)
  result=forecast5a.run(self.root,key,tr,E,self.parent.calibrate,binding,self.design(),self.guard);self.parent.verify_bundle(pk,bundle);return result
 def annual(self,key):
  import rank_stage5a
  rank_stage5a.require(self,key.fold)
  pk,tr,E,bundle,binding,upstream=self.load(key);p=self.root/'forecasts'/key.name;commit=json.loads((p/'COMMIT.json').read_text())
  if commit.get('spec',{}).get('bindings')!=binding or hmmfit5a.sha(p/'forecast.npz')!=commit.get('forecast_sha256'):raise ValueError('forecast dependency mismatch')
  with np.load(p/'forecast.npz',allow_pickle=False) as z:prediction={n:z[n].copy() for n in ('timestamp','B','weights','p')}
  grid,identity,hashes,exact,account=self.parent.market(key.fold)
  return account5a.run(self.root,key,E,prediction,design_sha=self.design(),forecast_commit_sha=hmmfit5a.sha(p/'COMMIT.json'),grid=grid,grid_identity=identity,grid_hashes=hashes,exact_direction=exact,replay_account=account,guard=self.guard)
