"""Synthetic-only freeze, four-path pilot and recovery stage adapters."""
import json,shutil
from pathlib import Path
import numpy as np
import config5a,filtercheck5a,gatefitcheck5a,hmmfit5a,hmmfitcheck5a,pilot5a,receipt5a,replay_bridge5a,stageplan5a
from keys5a import Key

def read(p):return json.loads(Path(p).read_text())
class Lifecycle:
 def __init__(self,root,ctx,core,library):self.root=Path(root).resolve(strict=True);self.ctx=ctx;self.core=core;self.library=Path(library)
 def guard(self):
  if self.ctx.guard() is not True or receipt5a._scope(self.root)!='synthetic':raise RuntimeError('fixture guard/scope lost')
 def _freeze_check(self,step,payload,root):
  self.guard();d=read(root/'DESIGN_FROZEN.json');m=read(root/'CODE_MANIFEST.json')
  if d.get('status')!='frozen_complete' or d.get('scope')!='synthetic-only' or d.get('pipeline_integrated') is not True or d.get('source_sha256')!=m:raise ValueError('synthetic design identity')
  for rel,want in m.items():
   if receipt5a.sha(root/'phase5a_runner'/rel)!=want:raise ValueError('synthetic source changed '+rel)
 def freeze(self,step,prior):
  self.guard();kit=self.root/'phase5a_runner';m={'src/'+p.name:receipt5a.sha(p) for p in sorted((kit/'src').iterdir()) if p.is_file() and p.suffix in ('.py','.c')};m['launch.sh']=receipt5a.sha(kit/'launch.sh')
  d={'status':'frozen_complete','scope':'synthetic-only','pipeline_integrated':True,'source_sha256':m,'schedule':[s.name for s in stageplan5a.PLAN if s.op!='rehearsal']}
  hmmfit5a._write_once(self.root/'CODE_MANIFEST.json',(json.dumps(m,sort_keys=True)+'\n').encode());hmmfit5a._write_once(self.root/'DESIGN_FROZEN.json',(json.dumps(d,sort_keys=True)+'\n').encode());receipt5a.commit(self.root,step,prior,artifacts=['CODE_MANIFEST.json','DESIGN_FROZEN.json'],metadata={'scope':'synthetic-only'},scientific_check=self._freeze_check)
 def _pilot_inputs(self,k):
  E=self.core.parent.evaluation(self.core.prior_key(k.fold,k.e,k.e,'X1',k.arm))
  if k.inherited:
   folder=self.root/'synthetic_parent/forecasts'/k.name;afolder=self.root/'synthetic_parent/accounts'/k.name;pred=pilot5a.npz(folder/'forecast.npz');parent=pilot5a.npz(afolder/'account.npz');bind={'forecast_commit_sha256':receipt5a.sha(folder/'COMMIT.json'),'parent_account_sha256':receipt5a.sha(afolder/'account.npz')}
  else:
   folder=self.root/'forecasts'/k.name;pred=pilot5a.npz(folder/'forecast.npz');parent=None;bind={'forecast_commit_sha256':receipt5a.sha(folder/'COMMIT.json'),'forecast_sha256':receipt5a.sha(folder/'forecast.npz')}
  if not np.array_equal(pred['timestamp'],E.t) or not np.array_equal(pred['B'],E.b) or not np.array_equal(np.sum(E.P*pred['weights'],axis=1),pred['p']):raise ValueError('synthetic pilot forecast mismatch')
  return E,pred,parent,bind
 def _pilot_check(self,step,payload,root):
  self.guard();m=read(root/'pilot/MODEL_REPLAY.json');days=m['days'];grid,ident,hashes,exact,account=self.core.parent.market(1);bounded=grid[:days*replay_bridge5a.DAY//100]
  if m.get('status')!='pass_pilot_component' or m.get('scope')!='synthetic-only' or set(m['accounts'])!={k.name for k in pilot5a.PILOT}:raise ValueError('synthetic pilot inventory')
  for k in pilot5a.PILOT:
   E,pred,parent,bind=self._pilot_inputs(k);folder=root/'pilot/accounts'/k.name;item=read(folder/'COMMIT.json');out=pilot5a.npz(folder/'account.npz')
   if item.get('sha256')!=receipt5a.sha(folder/'account.npz') or item.get('spec')!={'key':k.name,'bindings':bind,'days':days}:raise ValueError('synthetic pilot binding')
   replay_bridge5a.validate(k,E.t,E.b,pred['p'],bounded,exact,out,pilot_days=days)
   if k.inherited:replay_bridge5a.compare_prefix(parent,out)
 def pilot(self,step,prior):
  self.guard();grid,ident,hashes,exact,account=self.core.parent.market(1);days=7;bounded=grid[:days*replay_bridge5a.DAY//100];entries={}
  for k in pilot5a.PILOT:
   E,pred,parent,bind=self._pilot_inputs(k);out=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,account,pilot_days=days,parent=parent);item=pilot5a.Pilot.store(self.root,k,out,bind,days);entries[k.name]={'sha256':item['sha256'],'bindings':bind,'trades':len(out['trades']),'days':len(out['daily'])}
  if not any(x['trades'] for x in entries.values()):raise ValueError('synthetic pilot has no fills')
  hmmfit5a._write_once(self.root/'pilot/MODEL_REPLAY.json',(json.dumps({'status':'pass_pilot_component','scope':'synthetic-only','design_sha256':self.core.design(),'days':days,'accounts':entries},sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=['pilot/MODEL_REPLAY.json']+[f'pilot/accounts/{k.name}/{n}' for k in pilot5a.PILOT for n in ('account.npz','COMMIT.json')],metadata={'scope':'synthetic-only'},scientific_check=self._pilot_check)
 def validate_recovery(self,step,payload,root):
  self.guard();v=read(root/'pilot/INTEGRATED_VERIFIED.json')
  if v.get('status')!='pass' or v.get('scope')!='synthetic-only' or v.get('design_sha256')!=self.core.design() or v.get('canonical_accounts')!=4 or set(v.get('recovery',{}))!={'em','filter','gate','replay'} or any(x.get('status')!='pass' for x in v['recovery'].values()):raise ValueError('synthetic recovery mismatch')
  for item in v['recovery'].values():
   for rel,want in item['artifacts'].items():
    if receipt5a.sha(root/rel)!=want:raise ValueError('synthetic recovery artifact changed')
 def recovery(self,step,prior):
  self.guard();tmp=self.root/'tmp';tmp.mkdir(exist_ok=True);shutil.copyfile(self.library,tmp/'hmm_kernel5a_test.so')
  for module in (hmmfitcheck5a,filtercheck5a,gatefitcheck5a):module.run(self.root,self.ctx)
  k=Key(1,42,43,'X1H','N');E,pred,parent,bind=self._pilot_inputs(k);days=7;grid,ident,hashes,exact,account=self.core.parent.market(1);bounded=grid[:days*replay_bridge5a.DAY//100];old=pilot5a.npz(self.root/'pilot/accounts'/k.name/'account.npz');new=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,account,pilot_days=days);replay_bridge5a.compare_recovery(old,new)
  r={}
  for name,rel in (('em','receipts/hmm_em_recovery_fixture.json'),('filter','receipts/hmm_filter_recovery_fixture.json'),('gate','receipts/gate_recovery_fixture.json'),('replay',f'pilot/accounts/{k.name}/COMMIT.json')):r[name]={'status':'pass','artifacts':{rel:receipt5a.sha(self.root/rel)}}
  value={'status':'pass','scope':'synthetic-only','design_sha256':self.core.design(),'canonical_accounts':4,'model_replay_sha256':receipt5a.sha(self.root/'pilot/MODEL_REPLAY.json'),'recovery':r};hmmfit5a._write_once(self.root/'pilot/INTEGRATED_VERIFIED.json',(json.dumps(value,sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=['pilot/INTEGRATED_VERIFIED.json','pilot/MODEL_REPLAY.json'],metadata={'scope':'synthetic-only'},scientific_check=self.validate_recovery)
 def config(self,step,prior):
  obj=config5a.Config(self.root,self.ctx.guard,self.core,self);return obj.run(step,prior)
 def validate(self,step,payload,root):return self.validate_recovery(step,payload,root)
 def _config_check(self,step,payload,root):return config5a.Config(self.root,self.ctx.guard,self.core,self).validate(step,payload,root)
 def check(self,step,prior):
  fn={'freeze':self._freeze_check,'pilot':self._pilot_check,'recovery':self.validate_recovery,'config':self._config_check}.get(step.op)
  if fn is None:raise ValueError('unknown synthetic lifecycle stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=fn)
