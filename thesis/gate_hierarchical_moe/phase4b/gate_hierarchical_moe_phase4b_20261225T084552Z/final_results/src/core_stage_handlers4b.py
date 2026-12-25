"""Real crossed-gate, frozen-forecast and annual-account stage handlers.

This module supplies only completed, validated scientific operations. The
full provider must combine them with every other protocol stage before the
stageplan can run. No model is fitted merely by importing this module.
"""
import gc,hashlib,importlib,json,sys
from pathlib import Path
import numpy as np
import context4b,gate_bridge,kernels4b,model_stage4b,account_stage4b,replay_bridge
from epoch_store import EpochStore
import receipt4b

PROTOCOL='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'
def sha(p):return receipt4b.sha(Path(p))
def read(p):
 p=Path(p)
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 return json.loads(p.read_bytes())
def same(x,y,label):
 if x.dtype!=y.dtype or x.shape!=y.shape or not np.array_equal(x,y):raise ValueError('mismatch '+label)

class Core:
 def __init__(self,root,context,*,fixture_parent=None):
  self.root=Path(root).resolve(strict=True);self.context=context
  if fixture_parent is not None:
   # Explicit injection is confined to a marked private fixture beneath the
   # real run's tmp. It is rejected for the real production workspace.
   production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z'
   if production/'tmp' not in self.root.parents or receipt4b._scope(self.root)!='synthetic':raise ValueError('fixture parent forbidden outside isolated synthetic fixture')
   self.parent=fixture_parent
  else:self.parent=context4b.Parent(self.root,context.guard)
  self.grid_year=None;self.grid_array=None;self.grid_reader=None;self.exact=None;self.replay=None
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def design(self):
  self.guard();p=self.root/'DESIGN_FROZEN.json';d=read(p)
  if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or d.get('protocol_sha256')!=PROTOCOL:raise ValueError('missing frozen scientific design')
  versions=d.get('versions')
  if d.get('scope')!='synthetic-only' or versions is not None:
   import platform,torch,scipy,pyarrow,pandas,matplotlib
   actual={'python':platform.python_version(),'numpy':np.__version__,'torch':torch.__version__,'scipy':scipy.__version__,'pyarrow':pyarrow.__version__,'pandas':pandas.__version__,'matplotlib':matplotlib.__version__}
   if not isinstance(versions,dict) or any(versions.get(name)!=value for name,value in actual.items()):raise ValueError('frozen numerical environment changed')
  sources=d.get('code_sha256');src=self.root/'phase4b_runner/src'
  if not isinstance(sources,dict) or set(sources)!={p.name for p in src.glob('*.py')}:raise ValueError('frozen implementation inventory')
  inventory={'src/'+n:h for n,h in sources.items()};inventory['launch.sh']=d.get('launcher_sha256')
  if read(self.root/'CODE_MANIFEST.json')!=inventory or any(sha(src/n)!=h for n,h in sources.items()) or sha(self.root/'phase4b_runner/launch.sh')!=d.get('launcher_sha256'):raise ValueError('frozen implementation changed')
  evidence=d.get('evidence_sha256')
  if not isinstance(evidence,dict) or not evidence:raise ValueError('missing frozen evidence inventory')
  for name,want in evidence.items():
   path=self.root/name
   if not isinstance(name,str) or Path(name).is_absolute() or '..' in Path(name).parts or path.resolve()!=path or sha(path)!=want:raise ValueError('frozen evidence changed '+str(name))
  return sha(p)
 def _training(self,k):
  tr,up,base=self.parent.training(k)
  return tr,up,base
 def _bindings(self,k,design,up,base):
  return {'design_sha256':design,'upstream_sha256':up,'upstream':base,'fold':k.fold,'upstream_seed':k.e,'gate_seed':k.g,'condition':k.condition,'arm':k.arm}
 def _paths(self,k):
  return self.root/'models'/k.name,self.root/'forecasts'/k.name,self.root/'accounts'/k.name
 def _gate_check(self,step,payload,root):
  k=step.key;design=self.design();tr,up,_=self._training(k);model,_,_=self._paths(k);m=read(model/'COMMIT.json');fp=gate_bridge.fingerprint(k,tr['B_fit'],tr['B_validation'],design_sha256=design,upstream_sha256=up)
  if m.get('status')!='selected' or m.get('key')!=k.name or m.get('fingerprint')!=fp or m.get('design_sha256')!=design or m.get('upstream_sha256')!=up or sha(model/'selected.npz')!=m.get('selected_sha256'):raise ValueError('selected gate identity')
  store=EpochStore(root,model/'epochs',k,fp);state=store.load();head=read(model/'EPOCH_HEAD.json')
  if not state or head!={'fingerprint':fp,'key':k.name,'epoch':store.epoch,'sha256':store.head} or m.get('checkpoint_head')!=store.head or m.get('checkpoint_epoch')!=store.epoch or state['best_epoch']!=m['best_epoch'] or state['history']!=m['history'] or state['best_loss']!=m['best_loss'] or len(state['history'])!=m['final_epoch']:raise ValueError('selected gate checkpoint lineage')
  with np.load(model/'selected.npz',allow_pickle=False) as z:
   if set(z.files)!=set(state['best_state']):raise ValueError('selected state keys')
   for name in z.files:same(z[name],state['best_state'][name].detach().cpu().numpy(),name)
 def _forecast_check(self,step,payload,root):
  k=step.key;design=self.design();tr,up,base=self._training(k);model,folder,_=self._paths(k);mark=read(folder/'COMMIT.json');spec={'key':k.name,'model_commit_sha256':sha(model/'COMMIT.json'),'bindings':self._bindings(k,design,up,base)}
  if mark.get('status')!='pass' or mark.get('spec')!=spec or mark.get('E_labels_accessed') is not False or sha(folder/'forecast.npz')!=mark.get('forecast_sha256') or sha(folder/'calibration.json')!=mark.get('calibration_sha256'):raise ValueError('forecast receipt')
  E=self.parent.evaluation(k)
  with np.load(model/'selected.npz',allow_pickle=False) as z:weights={n:z[n].copy() for n in z.files}
  pred,score=kernels4b.forecast_new(k,weights,tr,E,self.parent.calibrate)
  if read(folder/'calibration.json')!=score['calibration']:raise ValueError('C calibration mismatch')
  with np.load(folder/'forecast.npz',allow_pickle=False) as z:
   expected={'timestamp':pred['timestamp'],'B':pred['B'],'weights':pred['weights'],'p':pred['p'],'joint':pred['joint'],'C_timestamp':tr['C'].t,'C_p':score['p'],'C_y':tr['C'].y}
   if set(z.files)!=set(expected):raise ValueError('forecast field inventory')
   for name,value in expected.items():same(z[name],value,name)
 def _grid(self,k):
  self.guard()
  q,ident,hashes,direction,replay=self.parent.market(k.fold)
  self.exact=direction;self.replay=replay
  return q,ident,hashes
 def _prediction(self,k):
  _,folder,_=self._paths(k);m=read(folder/'COMMIT.json')
  if sha(folder/'forecast.npz')!=m['forecast_sha256']:raise ValueError('forecast changed')
  with np.load(folder/'forecast.npz',allow_pickle=False) as z:return {x:z[x].copy() for x in ('timestamp','B','weights','p','joint')}
 def _annual_check(self,step,payload,root):
  k=step.key;design=self.design();_,folder,account=self._paths(k)
  if not (account/'COMMIT.json').is_file():raise ValueError('annual account not committed')
  E=self.parent.evaluation(k);prediction=self._prediction(k);q,ident,hashes=self._grid(k)
  lo,end,annual_end=replay_bridge._bounds(k,None)
  spec={'key':k.name,'fold':k.fold,'upstream_seed':k.e,'gate_seed':k.g,'condition':k.condition,'arm':k.arm,'screen':'p20','design_sha256':design,'forecast_commit_sha256':sha(folder/'COMMIT.json'),'clock_sha256':account_stage4b._digest(E.t),'breakout_sha256':account_stage4b._digest(E.b),'direction_sha256':account_stage4b._digest(prediction['p']),'grid_month_hashes':hashes,'grid_source_identity':list(ident),'lo':lo,'end':end,'annual_guard_end':annual_end,'execution_version':'phase4a-p20-gross-v1'}
  fingerprint=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
  marker=read(account/'COMMIT.json');target=account/'account.npz'
  if marker.get('status')!='pass' or marker.get('pilot') is not False or marker.get('fingerprint')!=fingerprint or marker.get('spec')!=spec or sha(target)!=marker.get('sha256'):raise ValueError('annual account commit mismatch')
  with np.load(target,allow_pickle=False) as z:out={name:z[name] for name in z.files}
  replay_bridge.validate(k,E.t,E.b,prediction['p'],q,self.exact,out)
 def gate(self,step,prior):
  k=step.key;design=self.design();tr,up,base=self._training(k)
  def event(row):print(json.dumps(row,sort_keys=True),flush=True)
  self.parent.verify_bundle(k,base)
  model_stage4b.fit_gate(self.root,k,tr,design,up,self.context.guard,event)
  self.parent.verify_bundle(k,base)
  p,_,_=self._paths(k);receipt4b.commit(self.root,step,prior,artifacts=[str((p/'COMMIT.json').relative_to(self.root)),str((p/'selected.npz').relative_to(self.root)),str((p/'EPOCH_HEAD.json').relative_to(self.root))],metadata={'design_sha256':design,'upstream_sha256':up},scientific_check=self._gate_check)
 def forecast(self,step,prior):
  k=step.key;design=self.design();tr,up,base=self._training(k);E=self.parent.evaluation(k)
  self.parent.verify_bundle(k,base)
  model_stage4b.forecast(self.root,k,tr,E,self.parent.calibrate,self._bindings(k,design,up,base),self.context.guard)
  self.parent.verify_bundle(k,base)
  _,p,_=self._paths(k);receipt4b.commit(self.root,step,prior,artifacts=[str((p/n).relative_to(self.root)) for n in ('COMMIT.json','forecast.npz','calibration.json')],metadata={'design_sha256':design,'upstream_sha256':up},scientific_check=self._forecast_check)
 def annual(self,step,prior):
  k=step.key;design=self.design();_,folder,p=self._paths(k);E=self.parent.evaluation(k);pred=self._prediction(k);q,ident,hashes=self._grid(k)
  account_stage4b.run(self.root,k,E,pred,design_sha=design,forecast_commit_sha=sha(folder/'COMMIT.json'),grid=q,grid_identity=ident,grid_hashes=hashes,exact_direction=self.exact,replay_account=self.replay,guard=self.context.guard)
  receipt4b.commit(self.root,step,prior,artifacts=[str((p/n).relative_to(self.root)) for n in ('COMMIT.json','account.npz')],metadata={'design_sha256':design},scientific_check=self._annual_check)
 def check(self,step,prior):
  validators={'gate':self._gate_check,'forecast':self._forecast_check,'annual':self._annual_check}
  if step.op not in validators:raise ValueError('not a core stage '+step.op)
  return receipt4b.read_verified(self.root,step,prior,scientific_check=validators[step.op])

def input_lo(year):
 from datetime import datetime,timezone
 return int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)
