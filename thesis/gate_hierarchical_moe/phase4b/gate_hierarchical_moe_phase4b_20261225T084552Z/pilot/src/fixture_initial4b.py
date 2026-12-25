"""Synthetic-only predecessor handlers using actual simulator validations.

These handlers write synthetic-scoped receipts only under the marked run/tmp
fixture. They never impersonate a Phase 4A predecessor or write real receipts.
"""
from pathlib import Path
import numpy as np
import receipt4b,linked4b,replay_bridge
from cross_keys import Key,INHERITED
from initial_stage_handlers4b import once,read

class FixtureInitial:
 def __init__(self,root,context,parent):
  self.root=Path(root).resolve(strict=True);self.context=context;self.parent=parent
  production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  if production/'tmp' not in self.root.parents or receipt4b._scope(self.root)!='synthetic':raise ValueError('isolated fixture required')
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('fixture guard lost')
 def _base(self,*,create=False):
  self.guard();refs={}
  for fold in (1,2,3):
   for seed in (42,43,44):
    k=Key(fold,seed,seed,'X1','A');p=self.parent._path(k)
    if create:self.parent._make(k)
    if not p.is_file() or p.is_symlink():raise ValueError('missing synthetic input')
    refs[str(p.relative_to(self.root))]=receipt4b.sha(p)
  return refs
 def _auth_check(self,step,payload,root):
  refs=self._base();item=read(root/'receipts/initial/authenticated.json')
  if item!={'status':'authenticated_synthetic','scope':'synthetic-only','inputs':refs}:raise ValueError('synthetic input manifest mismatch')
 def authenticate(self,step,prior):
  refs=self._base(create=True);p=self.root/'receipts/initial/authenticated.json';once(p,{'status':'authenticated_synthetic','scope':'synthetic-only','inputs':refs})
  receipt4b.commit(self.root,step,prior,artifacts=[str(p.relative_to(self.root)),*refs],metadata={'scope':'synthetic-only'},scientific_check=self._auth_check)
 def _inherited(self,k):
  self.guard();folder=self.parent.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_');p=folder/'account.npz';forecast=self.parent.parent/'forecasts'/k.upstream/'COMMIT.json'
  if not p.is_file() or not forecast.is_file() or not self.parent._path(k).is_file():raise ValueError('missing synthetic inherited account or input')
  E=self.parent.evaluation(k);q,ident,hashes,exact,replay=self.parent.market(k.fold)
  with np.load(p,allow_pickle=False) as z:out={name:z[name].copy() for name in z.files}
  replay_bridge.validate(k,E.t,E.b,E.p_ref,q,exact,out)
  return linked4b.Annual(k,linked4b.DATES[linked4b.PARTS[k.fold-1]].copy(),out['daily'],out['extrema'],'4a')
 def _inherit_check(self,step,payload,root):self._inherited(step.key)
 def inherit(self,step,prior):
  self.guard();k=step.key;item=self.parent.prepare_diagonal(k);self._inherited(k)
  forecast=self.parent.parent/'forecasts'/k.upstream/'COMMIT.json'
  receipt4b.commit(self.root,step,prior,artifacts=[item['path'],str(forecast.relative_to(self.root))],metadata={'scope':'synthetic-only'},scientific_check=self._inherit_check)
 def _control(self):
  rows=linked4b.diagonal_calculations([self._inherited(k) for k in INHERITED])
  for item in rows:
   if item['estimate'] is not None or item['valid']!=0 or item['undefined']!=5000:raise ValueError('synthetic zero-variance control mismatch')
  return rows
 def _control_check(self,step,payload,root):
  actual=read(root/'receipts/initial/diagonal_control.json')
  if actual!={'status':'pass_synthetic','rows':self._control(),'scope':'synthetic-only zero-variance paths'}:raise ValueError('synthetic diagonal control mismatch')
 def diagonal_control(self,step,prior):
  rows=self._control();p=self.root/'receipts/initial/diagonal_control.json';once(p,{'status':'pass_synthetic','rows':rows,'scope':'synthetic-only zero-variance paths'})
  receipt4b.commit(self.root,step,prior,artifacts=[str(p.relative_to(self.root))],metadata={'scope':'synthetic-only'},scientific_check=self._control_check)
 def check(self,step,prior):
  validators={'authenticate':self._auth_check,'inherit':self._inherit_check,'diagonal_control':self._control_check}
  if step.op not in validators:raise ValueError('not a synthetic initial stage')
  return receipt4b.read_verified(self.root,step,prior,scientific_check=validators[step.op])
