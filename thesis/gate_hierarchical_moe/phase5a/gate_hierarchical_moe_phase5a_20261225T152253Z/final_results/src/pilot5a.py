"""Four-policy integrated fold-1 pilot with genuine off-diagonal controls."""
import json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import hmmfit5a,rank_stage5a,replay_bridge5a,receipt5a
from keys5a import Key

PILOT=tuple(Key(1,42,43,c,a) for c in ('X1','X1H') for a in ('A','N'))
def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing pilot artifact '+str(p))
 return json.loads(p.read_text())
def npz(p):
 with np.load(p,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

class Pilot:
 def __init__(self,root,guard,core):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('pilot guard lost')
 def inputs(self,k):
  self._guard();pk=self.core.prior_key(k.fold,k.e,k.e,'X1',k.arm);E=self.core.parent.evaluation(pk);p4b=self.root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z'
  if k.inherited:
   folder=p4b/'forecasts'/k.name;afolder=p4b/'accounts'/k.name;m=read(folder/'COMMIT.json');am=read(afolder/'COMMIT.json')
   source={r['key']:r for r in read(self.root/'receipts/control_sources.json')['mapped']}[k.name]
   if hmmfit5a.sha(folder/'COMMIT.json')!=source['forecast_commit_sha256'] or hmmfit5a.sha(afolder/'COMMIT.json')!=source['account_commit_sha256'] or hmmfit5a.sha(afolder/'account.npz')!=source['account_sha256'] or hmmfit5a.sha(folder/'forecast.npz')!=m['forecast_sha256'] or am['sha256']!=source['account_sha256']:raise ValueError('off-diagonal pilot source changed')
   pred=npz(folder/'forecast.npz');parent=npz(afolder/'account.npz');bind={'forecast_commit_sha256':source['forecast_commit_sha256'],'parent_account_sha256':source['account_sha256']}
  else:
   folder=self.root/'forecasts'/k.name;m=read(folder/'COMMIT.json');pred=npz(folder/'forecast.npz');parent=None
   if hmmfit5a.sha(folder/'forecast.npz')!=m['forecast_sha256']:raise ValueError('pilot forecast changed')
   bind={'forecast_commit_sha256':hmmfit5a.sha(folder/'COMMIT.json'),'forecast_sha256':m['forecast_sha256']}
  if not np.array_equal(pred['timestamp'],E.t) or not np.array_equal(pred['B'],E.b):raise ValueError('pilot forecast clock/breakout mismatch')
  independent=np.einsum('ij,ij->i',E.P,pred['weights'])
  if not np.allclose(independent,pred['p'],rtol=0,atol=1e-12) or np.any(pred['p']<np.min(E.P,axis=1)-1e-12) or np.any(pred['p']>np.max(E.P,axis=1)+1e-12):raise ValueError('pilot mixture arithmetic')
  return E,pred,parent,bind
 @staticmethod
 def store(root,k,out,bind,days,after_write=lambda:None):
  folder=Path(root)/'pilot/accounts'/k.name;folder.mkdir(parents=True,mode=0o700,exist_ok=True);target=folder/'account.npz';marker=folder/'COMMIT.json';spec={'key':k.name,'bindings':bind,'days':days}
  if marker.exists():
   m=read(marker)
   if m.get('status')!='pass_pilot_account' or m.get('spec')!=spec or m.get('sha256')!=hmmfit5a.sha(target):raise ValueError('pilot account commitment changed')
   if out is not None:replay_bridge5a.compare_recovery(out,npz(target))
   return m
  if out is None:raise ValueError('missing uncommitted pilot output')
  if target.is_symlink():raise ValueError('unsafe pilot account')
  if target.exists():os.rename(target,target.with_name(target.name+'.interrupted.'+uuid.uuid4().hex))
  fd,tmp=tempfile.mkstemp(dir=folder,prefix='.pilot-',suffix='.npz')
  try:
   with os.fdopen(fd,'wb') as f:np.savez_compressed(f,**{n:out[n] for n in replay_bridge5a.FIELDS});f.flush();os.fsync(f.fileno())
   os.link(tmp,target)
  finally:Path(tmp).unlink(missing_ok=True)
  after_write();m={'status':'pass_pilot_account','spec':spec,'sha256':hmmfit5a.sha(target),'trades':len(out['trades'])};hmmfit5a._write_once(marker,(json.dumps(m,sort_keys=True)+'\n').encode());return m
 def validate(self,step,payload,root):
  self._guard();r=read(root/'pilot/MODEL_REPLAY.json');design=self.core.design();days=r.get('days');rank_stage5a.require(self.core,1)
  if r.get('status')!='pass_pilot_component' or r.get('design_sha256')!=design or not isinstance(days,int) or not 7<=days<365 or set(r.get('accounts',{}))!={k.name for k in PILOT}:raise ValueError('pilot inventory')
  boundary=read(root/'pilot/BOUNDARY.json')
  if boundary!={'status':'chosen','design_sha256':design,'days':days,'bindings':{k.name:r['accounts'][k.name]['bindings'] for k in PILOT}}:raise ValueError('pilot boundary binding')
  grid,ident,hashes,exact,replay=self.core.parent.market(1);bounded=grid[:days*replay_bridge5a.DAY//100]
  for k in PILOT:
   E,pred,parent,bind=self.inputs(k);folder=root/'pilot/accounts'/k.name;mark=read(folder/'COMMIT.json');entry=r['accounts'][k.name]
   if mark.get('status')!='pass_pilot_account' or mark.get('spec')!={'key':k.name,'bindings':bind,'days':days} or mark.get('sha256')!=hmmfit5a.sha(folder/'account.npz') or entry.get('sha256')!=mark['sha256'] or entry.get('bindings')!=bind:raise ValueError('pilot account binding')
   out=npz(folder/'account.npz');replay_bridge5a.validate(k,E.t,E.b,pred['p'],bounded,exact,out,pilot_days=days)
   if k.inherited:replay_bridge5a.compare_prefix(parent,out)
   if entry.get('trades')!=len(out['trades']) or entry.get('days')!=len(out['daily']):raise ValueError('pilot counts')
 def run(self,step,prior):
  self._guard();rank_stage5a.require(self.core,1);design=self.core.design();marker=self.root/'pilot/MODEL_REPLAY.json';boundary=self.root/'pilot/BOUNDARY.json';grid,identity,hashes,exact,replay=self.core.parent.market(1)
  if not marker.exists():
   if not boundary.exists() and any((self.root/'pilot/accounts'/k.name/'COMMIT.json').exists() for k in PILOT):raise ValueError('pilot committed without boundary')
   if boundary.exists():
    frozen=read(boundary);days=frozen['days'];bounded=grid[:days*replay_bridge5a.DAY//100];trial={}
    if frozen.get('status')!='chosen' or frozen.get('design_sha256')!=design or not 7<=days<365 or set(frozen['bindings'])!={k.name for k in PILOT}:raise ValueError('pilot boundary changed')
    for k in PILOT:
     E,pred,parent,bind=self.inputs(k)
     if frozen['bindings'][k.name]!=bind:raise ValueError('pilot binding changed')
     folder=self.root/'pilot/accounts'/k.name
     if (folder/'COMMIT.json').exists():self.store(self.root,k,None,bind,days);out=npz(folder/'account.npz');replay_bridge5a.validate(k,E.t,E.b,pred['p'],bounded,exact,out,pilot_days=days)
     else:out=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,replay,pilot_days=days,parent=parent)
     if k.inherited:replay_bridge5a.compare_prefix(parent,out)
     trial[k]=(out,bind)
   else:
    for days in range(7,365):
     bounded=grid[:days*replay_bridge5a.DAY//100];trial={}
     for k in PILOT:
      E,pred,parent,bind=self.inputs(k)
      try:out=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,replay,pilot_days=days,parent=parent)
      except RuntimeError as err:
       if str(err)=='unresolved_position_or_order':break
       raise
      trial[k]=(out,bind)
     if len(trial)==len(PILOT):break
    else:raise RuntimeError('no common flat pilot boundary')
    hmmfit5a._write_once(boundary,(json.dumps({'status':'chosen','design_sha256':design,'days':days,'bindings':{k.name:bind for k,(_,bind) in trial.items()}},sort_keys=True)+'\n').encode())
   if not any(len(out['trades']) for out,_ in trial.values()):raise ValueError('pilot has no verified fills')
   entries={}
   for k,(out,bind) in trial.items():
    committed=self.store(self.root,k,out,bind,days);entries[k.name]={'sha256':committed['sha256'],'bindings':bind,'trades':len(out['trades']),'days':len(out['daily'])}
   hmmfit5a._write_once(marker,(json.dumps({'status':'pass_pilot_component','design_sha256':design,'days':days,'accounts':entries,'scope':'four pilot prefixes only; no annual accounts counted'},sort_keys=True)+'\n').encode())
  artifacts=['pilot/MODEL_REPLAY.json','pilot/BOUNDARY.json']+[f'pilot/accounts/{k.name}/{n}' for k in PILOT for n in ('account.npz','COMMIT.json')]
  receipt5a.commit(self.root,step,prior,artifacts=artifacts,metadata={'design_sha256':design},scientific_check=self.validate)
