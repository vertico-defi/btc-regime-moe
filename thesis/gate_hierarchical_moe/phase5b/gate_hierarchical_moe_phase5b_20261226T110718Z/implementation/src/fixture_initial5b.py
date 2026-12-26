"""Synthetic-only source, control, test and freeze adapters for rehearsal."""
import json,runpy
from pathlib import Path
import numpy as np
import fit_stage5b,initial5b,models5b,receipt5b,stageplan5b,store5b,training5b
from registry5b import KEYS
OPS=initial5b.OPS
class FixtureInitial:
 def __init__(self,root,guard,parent):self.root=Path(root).resolve(strict=True);self.guard=guard;self.parent=parent
 def _guard(self):
  if self.guard() is not True or receipt5b._scope(self.root)!='synthetic':raise RuntimeError('fixture guard or scope lost')
 def _authenticate(self):
  self._guard();self.parent.prepare();count=0
  for y in range(2022,2026):
   for m in range(1,13):
    n=f'{y:04d}-{m:02d}';raw=self.root/'synthetic_parent/features'/f'{n}.npz';out=self.root/'features'/f'{n}.npz'
    with np.load(raw,allow_pickle=False) as x, np.load(out,allow_pickle=False) as z:
     S=models5b.signals(x['X'],x['U'],x['L'])
     if not np.array_equal(x['timestamp'],z['timestamp']) or any(not np.array_equal(z[f'signal_fold{f}'],S) for f in (1,2,3)):raise ValueError('synthetic feature arithmetic')
     count+=len(S)
  for f in (1,2,3):training5b.load_training(self.root,f,self.guard)
  return {'status':'pass_synthetic_inputs','scope':'synthetic-only','months':48,'rows':count}
 def _inherit(self,key):
  self._guard();binding=self.parent.prepare_control(key);folder=self.root/'synthetic_parent/accounts'/key.name;forecast=self.root/'synthetic_parent/forecasts'/f'fold{key.fold}_e{key.seed}.npz';v={'status':'pass_synthetic_inherited_audit','scope':'synthetic-only','key':key.name,'synthetic_simulation_executed':True,'account_commit_sha256':fit_stage5b.bytes_sha(folder/'COMMIT.json'),'account_sha256':fit_stage5b.bytes_sha(folder/'arrays.npz'),'forecast_commit_sha256':fit_stage5b.bytes_sha(forecast),'binding_sha256':fit_stage5b.bytes_sha(folder/'binding.json')};store5b.put_once(self.root/'receipts/legacy'/f'{key.name}.json',store5b.encode(v));return v
 def _control(self):
  self._guard();items={}
  for key in KEYS:
   if key.inherited:
    path=self.root/'receipts/legacy'/f'{key.name}.json';v=initial5b._read(path)
    if v!=self._inherit(key):raise ValueError('fixture control changed')
    items[key.name]=fit_stage5b.bytes_sha(path)
  if len(items)!=18:raise ValueError('fixture inherited inventory')
  value={'status':'pass_18_inherited_accounts','scope':'synthetic-only','accounts':18,'receipts':items,'synthetic_simulations_executed':True};store5b.put_once(self.root/'receipts/legacy_accounts.json',store5b.encode(value));return value
 def _freeze(self):
  self._guard();sources=initial5b._sources(self.root);tests=initial5b._read(self.root/'receipts/tests/RESULT.json')
  if tests.get('source_sha256')!=sources or tests.get('status')!='pass_guarded_automated_tests':raise ValueError('fixture tests changed')
  evidence={name:fit_stage5b.bytes_sha(self.root/name) for name in ('receipts/feature_audit.json','receipts/label_audit.json')};design={'status':'frozen_complete','scope':'synthetic','pipeline_integrated':True,'connected_rehearsal':'fixture_in_progress','protocol_sha256':initial5b.PROTOCOL,'source_sha256':sources,'evidence_sha256':evidence,'stage_order':[x.name for x in stageplan5b.PLAN if x.op!='rehearsal'],'synthetic_only':True};store5b.put_once(self.root/'CODE_MANIFEST.json',store5b.encode(sources));store5b.put_once(self.root/'DESIGN_FROZEN.json',store5b.encode(design));return design
 def _artifacts(self,step):
  if step.op=='authenticate':return ['receipts/AUTHENTICATED.json']
  if step.op=='inherit':return [f'receipts/legacy/{step.key.name}.json']+[f'synthetic_parent/accounts/{step.key.name}/'+x for x in ('binding.json','arrays.npz','COMMIT.json')]
  if step.op=='control':return ['receipts/legacy_accounts.json']
  if step.op=='tests':return ['receipts/tests/RESULT.json']
  if step.op=='freeze':return ['CODE_MANIFEST.json','DESIGN_FROZEN.json']
  raise ValueError('unknown fixture initial stage')
 def _validate(self,step,payload,root):
  self._guard()
  if root!=self.root or set(payload['artifacts'])!=set(self._artifacts(step)):raise ValueError('fixture initial artifacts')
  if step.op=='authenticate':
   if initial5b._read(root/'receipts/AUTHENTICATED.json')!=self._authenticate():raise ValueError('fixture inputs changed')
  elif step.op=='inherit':
   if initial5b._read(root/'receipts/legacy'/f'{step.key.name}.json')!=self._inherit(step.key):raise ValueError('fixture control changed')
  elif step.op=='control':self._control()
  elif step.op=='tests':
   if initial5b._read(root/'receipts/tests/RESULT.json')['source_sha256']!=initial5b._sources(root):raise ValueError('fixture tests changed')
  elif step.op=='freeze':
   d=initial5b._read(root/'DESIGN_FROZEN.json')
   if d.get('scope')!='synthetic' or d.get('connected_rehearsal')!='fixture_in_progress' or d.get('source_sha256')!=initial5b._sources(root):raise ValueError('fixture freeze changed')
 def run(self,step,prior):
  self._guard()
  if step.op=='authenticate':store5b.put_once(self.root/'receipts/AUTHENTICATED.json',store5b.encode(self._authenticate()))
  elif step.op=='inherit':self._inherit(step.key)
  elif step.op=='control':self._control()
  elif step.op=='tests':
   runpy.run_path(str(self.root/'phase5b_runner/src/tests5b.py'),run_name='__main__');store5b.put_once(self.root/'receipts/tests/RESULT.json',store5b.encode({'status':'pass_guarded_automated_tests','scope':'synthetic-only','source_sha256':initial5b._sources(self.root)}))
  elif step.op=='freeze':self._freeze()
  else:raise ValueError('unknown fixture stage')
  receipt5b.commit(self.root,step,prior,artifacts=self._artifacts(step),metadata={'scope':'synthetic-only'},scientific_check=self._validate)
 def check(self,step,prior):return receipt5b.read_verified(self.root,step,prior,scientific_check=self._validate)
 def handlers(self):return {op:self.run for op in OPS}
