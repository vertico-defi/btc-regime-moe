"""Frozen design and real-data pilot lifecycle. No work occurs on import."""
import hashlib,json,os,platform,tempfile
from pathlib import Path
import numpy as np
import receipt4b
from cross_keys import KEYS,PILOT,SEEDS,PARENT_DESIGN
from model_stage4b import _npz,_preserve_uncommitted,sha
from initial_stage_handlers4b import once
import kernels4b,replay_bridge

PROTOCOL='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'
OPS=frozenset(('freeze','pilot','recovery','config'))
def read(p):
 p=Path(p)
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing lifecycle artifact '+str(p))
 return json.loads(p.read_bytes())
def _npz_read(p):
 with np.load(p,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
class Lifecycle:
 def __init__(self,root,context,core):self.root=Path(root).resolve(strict=True);self.context=context;self.core=core
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def _design(self,prior):
  self.guard()
  import scipy,torch,pyarrow,pandas,matplotlib,subprocess,rehearsal4b,supervisor4b,tests_evidence4b
  if not supervisor4b._budget_valid(self.root):raise ValueError('unverified output disk reserve')
  # This validates a completed connected isolated fixture, not a test count.
  rehearsal=rehearsal4b.verify(self.root);tests=tests_evidence4b.verify(self.root)
  if prior.get('rehearsal')!=receipt4b.sha(self.root/'receipts/stages/rehearsal.json'):raise ValueError('unbound connected rehearsal')
  sources={p.name:sha(p) for p in sorted((self.root/'phase4b_runner/src').glob('*.py'))};launcher=sha(self.root/'phase4b_runner/launch.sh')
  parent=self.core.parent;science=parent.science
  evidence={rehearsal['path']:rehearsal['sha256'],tests['path']:tests['sha256'],'receipts/predecessor_partial.json':sha(self.root/'receipts/predecessor_partial.json'),'receipts/adoption_lineage.json':sha(self.root/'receipts/adoption_lineage.json'),'space_budget.json':sha(self.root/'space_budget.json')}
  for k in KEYS:
   if k.inherited:
    for prefix in ('model_parity_','account_state_'):
     p=self.root/'receipts'/(prefix+k.name+'.json');evidence[str(p.relative_to(self.root))]=sha(p)
  counts={'upstream_packages':9,'cells':27,'new_gates':72,'inherited_gates':36,'scoring_slopes':108,'new_annual':72,'inherited_annual':36,'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}
  deps={str(k):v for k,v in science['files'].items() if k.startswith(('forecasts/','cells/')) and k.endswith('COMMIT.json')}
  design={'status':'frozen_complete','pipeline_integrated':True,'protocol_sha256':PROTOCOL,'parent_design_sha256':PARENT_DESIGN,'parent_science_sha256':sha(parent.parent/'SCIENCE_COMPLETE.json'),'code_sha256':sources,'launcher_sha256':launcher,'evidence_sha256':evidence,'upstream_commit_sha256':deps,'registered_keys':[k.name for k in KEYS],'counts':counts,'randomness':'p3a|fold|gate_seed|model|purpose|epoch SHA-256 first eight bytes big-endian modulo 2^63; AN order','training':{'optimizer':'Adam','lr':0.001,'betas':[0.9,0.999],'epsilon':1e-8,'batch':512,'max_epochs':300,'patience':20,'min_improvement':1e-7},'evaluation':{'screen':'p20','bootstrap_blocks':[7,3,14],'draws':5000,'seeds':list(SEEDS),'primary':'T_off','costs':0,'reserved_start_ms':1767225600000},'guard':{'worker_count':1,'cpu_only':True,'max_threads':1,'minimum_nice':15,'io_priority':'idle when available','poll_seconds':2,'heartbeat_max_age_seconds':3,'minimum_available_gib':2,'healthy_samples':3},'exclusions':['2026 market observations','live observations','new expert training','real trading','checkpoints and private records from publication'],'versions':{'python':platform.python_version(),'numpy':np.__version__,'torch':str(torch.__version__),'scipy':scipy.__version__,'pyarrow':pyarrow.__version__,'pandas':pandas.__version__,'matplotlib':matplotlib.__version__,'git':subprocess.check_output(['git','--version'],text=True,timeout=10).splitlines()[0],'pdflatex':subprocess.check_output(['pdflatex','--version'],text=True,timeout=10).splitlines()[0],'bubblewrap':subprocess.check_output(['bwrap','--version'],text=True,timeout=10).splitlines()[0]}}
  return design,{'src/'+n:h for n,h in sources.items()}|{'launch.sh':launcher}
 def _freeze_check(self,step,payload,root):
  d=read(root/'DESIGN_FROZEN.json');m=read(root/'CODE_MANIFEST.json')
  expected={'src/'+n:h for n,h in d['code_sha256'].items()}|{'launch.sh':d['launcher_sha256']}
  if m!=expected or d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or d.get('protocol_sha256')!=PROTOCOL or d.get('parent_design_sha256')!=PARENT_DESIGN or len(d.get('registered_keys',[]))!=108:raise ValueError('frozen design identity')
  if any(sha(root/'phase4b_runner/src'/n)!=h for n,h in d['code_sha256'].items()) or sha(root/'phase4b_runner/launch.sh')!=d['launcher_sha256']:raise ValueError('frozen source changed')
  for rel,h in d['evidence_sha256'].items():
   if sha(root/rel)!=h:raise ValueError('frozen evidence changed '+rel)
  import rehearsal4b,tests_evidence4b
  for r in (rehearsal4b.verify(root),tests_evidence4b.verify(root)):
   if d['evidence_sha256'].get(r['path'])!=r['sha256']:raise ValueError('rehearsal or test evidence changed')
 def freeze(self,step,prior):
  d,m=self._design(prior);once(self.root/'CODE_MANIFEST.json',m);once(self.root/'DESIGN_FROZEN.json',d)
  receipt4b.commit(self.root,step,prior,artifacts=['CODE_MANIFEST.json','DESIGN_FROZEN.json','space_budget.json'],metadata={'protocol_sha256':PROTOCOL},scientific_check=self._freeze_check)
 def _config_payload(self):
  p=self.root/'pilot/INTEGRATED_VERIFIED.json';v=read(p);d=sha(self.root/'DESIGN_FROZEN.json')
  if v.get('status')!='pass' or v.get('design_sha256')!=d or v.get('canonical_accounts')!=8 or any(x.get('status')!='pass' for x in v.get('recovery',{}).values()) or len(v.get('recovery',{}))<2:raise ValueError('integrated pilot not verified')
  return {'status':'frozen_complete','design_sha256':d,'pilot_sha256':sha(p),'upstream_packages':9,'crossed_cells':27,'new_gate_fits':72,'inherited_gates':36,'annual_accounts':108,'linked_accounts':36,'daily_returns':39456,'contrasts':20,'intervals':60,'screen':'p20','costs':0}
 def _config_check(self,step,payload,root):
  if read(root/'CONFIG_FROZEN.json')!=self._config_payload():raise ValueError('production config changed')
 def config(self,step,prior):
  once(self.root/'CONFIG_FROZEN.json',self._config_payload());receipt4b.commit(self.root,step,prior,artifacts=['CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json'],metadata={'design_sha256':sha(self.root/'DESIGN_FROZEN.json')},scientific_check=self._config_check)
 def check(self,step,prior):
  validators={'freeze':self._freeze_check,'pilot':self._pilot_check,'recovery':self._recovery_check,'config':self._config_check}
  return receipt4b.read_verified(self.root,step,prior,scientific_check=validators[step.op])
 def _pilot_inputs(self,k):
  E=self.core.parent.evaluation(k)
  if k.inherited:
   folder=self.core.parent.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_')
   parent=_npz_read(folder/'account.npz')
   pred={'timestamp':E.t,'B':E.b,'weights':E.w_ref,'p':E.p_ref}
   bind={'forecast_commit_sha256':self.core.parent.pin(k,'forecasts'),'parent_account_sha256':sha(folder/'account.npz')}
  else:
   folder=self.root/'forecasts'/k.name;mark=read(folder/'COMMIT.json');pred=self.core._prediction(k);parent=None
   bind={'forecast_commit_sha256':sha(folder/'COMMIT.json'),'forecast_sha256':mark['forecast_sha256']}
  # Independent arithmetic and convexity checks are in addition to exact saved mixture checks.
  independent=np.einsum('ij,ij->i',E.P,pred['weights'])
  if not np.allclose(independent,pred['p'],rtol=0,atol=1e-12) or np.any(pred['p']<np.min(E.P,axis=1)-1e-12) or np.any(pred['p']>np.max(E.P,axis=1)+1e-12):raise ValueError('independent pilot mixture arithmetic')
  return E,pred,parent,bind
 @staticmethod
 def _pilot_store(root,k,out,bind,days,after_write=lambda:None):
  folder=Path(root)/'pilot/accounts'/k.name;folder.mkdir(parents=True,mode=0o700,exist_ok=True)
  path=folder/'account.npz';marker=folder/'COMMIT.json';spec={'key':k.name,'bindings':bind,'days':days}
  if marker.exists():
   x=read(marker)
   if x.get('status')!='pass_pilot_account' or x.get('spec')!=spec or x.get('sha256')!=sha(path):raise ValueError('pilot account commit mismatch')
   if out is not None:replay_bridge.compare_recovery(out,_npz_read(path))
   return x
  if out is None:raise ValueError('missing uncommitted pilot output')
  _preserve_uncommitted(path);_npz(path,{n:out[n] for n in replay_bridge.FIELDS});after_write()
  x={'status':'pass_pilot_account','spec':spec,'sha256':sha(path),'trades':len(out['trades'])};once(marker,x);return x
 @staticmethod
 def _pilot_binding(item,path,bind):
  if item.get('bindings')!=bind or item.get('sha256')!=sha(path):raise ValueError('pilot account binding')
 def _pilot_check(self,step,payload,root):
  from cross_keys import PILOT_CONTROLS
  self.guard();record=read(root/'pilot/MODEL_REPLAY.json');design=sha(root/'DESIGN_FROZEN.json');days=record.get('days')
  if record.get('status')!='pass_pilot_component' or record.get('design_sha256')!=design or not isinstance(days,int) or not 7<=days<365:raise ValueError('pilot component identity')
  keys=tuple(PILOT_CONTROLS)+tuple(PILOT)
  if set(record.get('accounts',{}))!={k.name for k in keys}:raise ValueError('pilot account inventory')
  boundary=read(root/'pilot/BOUNDARY.json')
  if boundary!={'status':'chosen','design_sha256':design,'days':days,'bindings':{k.name:record['accounts'][k.name]['bindings'] for k in keys}}:raise ValueError('pilot boundary binding')
  grid,ident,hashes,exact,replay=self.core.parent.market(1);bounded=grid[:days*replay_bridge.DAY//100]
  for k in keys:
   E,pred,parent,bind=self._pilot_inputs(k);item=record['accounts'][k.name];path=root/'pilot/accounts'/k.name/'account.npz'
   self._pilot_binding(item,path,bind)
   marker=read(path.parent/'COMMIT.json')
   if marker.get('status')!='pass_pilot_account' or marker.get('sha256')!=item['sha256'] or marker.get('spec')!={'key':k.name,'bindings':bind,'days':days}:raise ValueError('pilot account commit')
   out=_npz_read(path);replay_bridge.validate(k,E.t,E.b,pred['p'],bounded,exact,out,pilot_days=days)
   if k.inherited:replay_bridge.compare_prefix(parent,out)
   if item.get('trades')!=len(out['trades']) or item.get('days')!=len(out['daily']):raise ValueError('pilot account counts')
 def _pilot_existing(self,k,E,pred,parent,bind,days,bounded,exact):
  folder=self.root/'pilot/accounts'/k.name;marker=folder/'COMMIT.json'
  if marker.is_symlink():raise ValueError('unsafe pilot account marker')
  if not marker.exists():return None
  committed=self._pilot_store(self.root,k,None,bind,days);out=_npz_read(folder/'account.npz')
  replay_bridge.validate(k,E.t,E.b,pred['p'],bounded,exact,out,pilot_days=days)
  if k.inherited:replay_bridge.compare_prefix(parent,out)
  return out,committed
 def pilot(self,step,prior):
  from cross_keys import PILOT_CONTROLS
  self.guard();design=sha(self.root/'DESIGN_FROZEN.json');p=self.root/'pilot/MODEL_REPLAY.json';boundary=self.root/'pilot/BOUNDARY.json'
  all_keys=tuple(PILOT_CONTROLS)+tuple(PILOT)
  if p.is_symlink() or boundary.is_symlink():raise ValueError('unsafe pilot marker')
  if not boundary.exists() and any((self.root/'pilot/accounts'/k.name/'COMMIT.json').exists() for k in all_keys):raise ValueError('committed pilot account without frozen boundary')
  if not p.exists():
   grid,ident,hashes,exact,replay=self.core.parent.market(1);outputs={}
   if boundary.exists():
    frozen=read(boundary);days=frozen.get('days')
    if frozen.get('status')!='chosen' or frozen.get('design_sha256')!=design or not isinstance(days,int) or not 7<=days<365 or set(frozen.get('bindings',{}))!={k.name for k in all_keys}:raise ValueError('pilot boundary identity')
    bounded=grid[:days*replay_bridge.DAY//100]
    for k in all_keys:
     self.guard();E,pred,parent,bind=self._pilot_inputs(k)
     if frozen['bindings'][k.name]!=bind:raise ValueError('pilot boundary binding changed')
     existing=self._pilot_existing(k,E,pred,parent,bind,days,bounded,exact)
     if existing is None:
      out=kernels4b.account(k,E,pred,grid=bounded,exact_direction=exact,replay_account=replay,pilot_days=days,parent=parent)
      committed=self._pilot_store(self.root,k,out,bind,days)
     else:out,committed=existing
     outputs[k]=(out,bind,committed)
   else:
    for days in range(7,365):
     bounded=grid[:days*replay_bridge.DAY//100];trial={}
     for k in all_keys:
      self.guard();E,pred,parent,bind=self._pilot_inputs(k)
      try:out=kernels4b.account(k,E,pred,grid=bounded,exact_direction=exact,replay_account=replay,pilot_days=days,parent=parent)
      except RuntimeError as err:
       if str(err)=='unresolved_position_or_order':break
       raise
      trial[k]=(out,bind)
     if len(trial)==len(all_keys):break
    else:raise RuntimeError('no common flat pilot boundary within the evaluation year')
    if not any(len(out['trades']) for out,_ in trial.values()):raise ValueError('pilot has no verified fills')
    once(boundary,{'status':'chosen','design_sha256':design,'days':days,'bindings':{k.name:bind for k,(_,bind) in trial.items()}})
    for k,(out,bind) in trial.items():outputs[k]=(out,bind,self._pilot_store(self.root,k,out,bind,days))
   if not any(len(out['trades']) for out,_,_ in outputs.values()):raise ValueError('pilot has no verified fills')
   entries={k.name:{'sha256':committed['sha256'],'bindings':bind,'trades':len(out['trades']),'days':len(out['daily'])} for k,(out,bind,committed) in outputs.items()}
   once(p,{'status':'pass_pilot_component','design_sha256':design,'days':days,'accounts':entries,'independent_arithmetic':'full E einsum and convex hull; independent replay/state checks','scope':'pilot prefixes only; not annual production'})
  artifacts=['pilot/MODEL_REPLAY.json','pilot/BOUNDARY.json']+[f'pilot/accounts/{k.name}/{name}' for k in all_keys for name in ('account.npz','COMMIT.json')]
  receipt4b.commit(self.root,step,prior,artifacts=artifacts,metadata={'design_sha256':design},scientific_check=self._pilot_check)
 def _recovery_check(self,step,payload,root):
  p=read(root/'pilot/INTEGRATED_VERIFIED.json');design=sha(root/'DESIGN_FROZEN.json')
  if p.get('status')!='pass' or p.get('design_sha256')!=design or p.get('canonical_accounts')!=8 or p.get('model_replay_sha256')!=sha(root/'pilot/MODEL_REPLAY.json'):raise ValueError('pilot recovery identity')
  r=p.get('recovery',{})
  if set(r)!={'gate_checkpoint','pilot_account'} or any(x.get('status')!='pass' for x in r.values()):raise ValueError('pilot recovery evidence')
  for x in r.values():
   for rel,h in x.get('artifacts',{}).items():
    if sha(root/rel)!=h:raise ValueError('recovery artifact changed '+rel)
 def recovery(self,step,prior):
  import shutil,uuid
  import model_stage4b
  from cross_keys import Key
  self.guard();design=sha(self.root/'DESIGN_FROZEN.json');target=self.root/'pilot/INTEGRATED_VERIFIED.json'
  if not target.exists():
   k=Key(1,42,43,'X1','N');tr,up,base=self.core.parent.training(k);self.core.parent.verify_bundle(k,base)
   scratch=self.root/'pilot/recovery'/uuid.uuid4().hex;left=scratch/'interrupted';right=scratch/'uninterrupted';left.mkdir(parents=True,mode=0o700);right.mkdir(mode=0o700)
   def interrupt(row):
    if row['epoch']==2:raise InterruptedError('isolated gate checkpoint interruption')
   try:model_stage4b.fit_gate(left,k,tr,design,up,self.context.guard,interrupt)
   except InterruptedError:pass
   else:raise ValueError('gate recovery test did not interrupt')
   a=model_stage4b.fit_gate(left,k,tr,design,up,self.context.guard);b=model_stage4b.fit_gate(right,k,tr,design,up,self.context.guard)
   if a['history']!=b['history'] or a['best_epoch']!=b['best_epoch'] or a['best_loss']!=b['best_loss']:raise ValueError('gate recovery training history mismatch')
   x=_npz_read(left/'models'/k.name/'selected.npz');y=_npz_read(right/'models'/k.name/'selected.npz')
   if set(x)!=set(y) or any(not np.array_equal(x[n],y[n]) for n in x):raise ValueError('gate recovery selected weights mismatch')
   source=_npz_read(self.root/'models'/k.name/'selected.npz')
   if set(x)!=set(source) or any(not np.array_equal(x[n],source[n]) for n in x):raise ValueError('recovery differs from pilot selected gate')
   E,recovered_prediction,parent,bind=self._pilot_inputs(k)
   left_prediction,left_cal=kernels4b.forecast_new(k,x,tr,E,self.core.parent.calibrate)
   right_prediction,right_cal=kernels4b.forecast_new(k,y,tr,E,self.core.parent.calibrate)
   for name in ('timestamp','B','weights','p','joint'):
    if not np.array_equal(left_prediction[name],right_prediction[name]) or not np.array_equal(left_prediction[name],recovered_prediction[name]):raise ValueError('gate recovery forecast mismatch '+name)
   if left_cal['calibration']!=right_cal['calibration'] or not np.array_equal(left_cal['p'],right_cal['p']) or not np.array_equal(left_cal['weights'],right_cal['weights']):raise ValueError('gate recovery C scoring mismatch')
   self.core.parent.verify_bundle(k,base)
   # Recompute one isolated pilot account; interrupted bytes are kept separate.
   p=read(self.root/'pilot/MODEL_REPLAY.json');days=p['days'];grid,ident,hashes,exact,replay=self.core.parent.market(1);bounded=grid[:days*replay_bridge.DAY//100]
   E,pred,parent,bind=self._pilot_inputs(k);out=kernels4b.account(k,E,pred,grid=bounded,exact_direction=exact,replay_account=replay,pilot_days=days,parent=None)
   earlier=_npz_read(self.root/'pilot/accounts'/k.name/'account.npz');replay_bridge.compare_recovery(earlier,out)
   interrupted=scratch/'pilot/accounts'/k.name/'account.npz';interrupted_commit=interrupted.parent/'COMMIT.json'
   def interrupt_account():raise InterruptedError('isolated pilot account before commit')
   try:self._pilot_store(scratch,k,out,bind,days,interrupt_account)
   except InterruptedError:pass
   else:raise ValueError('account recovery test did not interrupt')
   if interrupted_commit.exists():raise ValueError('interrupted account was committed')
   again=kernels4b.account(k,E,pred,grid=bounded,exact_direction=exact,replay_account=replay,pilot_days=days,parent=None);replay_bridge.compare_recovery(out,again)
   self._pilot_store(scratch,k,again,bind,days);recovered=interrupted
   replay_bridge.compare_recovery(_npz_read(recovered),earlier)
   # The earlier pilot account remains hash-identical throughout the isolated recovery test.
   original=self.root/'pilot/accounts'/k.name/'account.npz';expected=p['accounts'][k.name]['sha256']
   if sha(original)!=expected:raise ValueError('committed pilot account changed')
   from unittest.mock import patch
   with patch.object(kernels4b,'account',side_effect=AssertionError('committed pilot was replayed')):
    if self._pilot_existing(k,E,pred,None,bind,days,bounded,exact) is None:raise ValueError('committed pilot account was not reused')
    self._pilot_check(None,None,self.root)
   bad=dict(p['accounts'][k.name],sha256='0'*64)
   try:self._pilot_binding(bad,original,bind)
   except ValueError:pass
   else:raise ValueError('corrupt pilot receipt was accepted')
   remnants=sorted(interrupted.parent.glob('account.npz.interrupted.*'))
   if len(remnants)!=1:raise ValueError('interrupted account remnants missing')
   files={'gate_interrupted':str((left/'models'/k.name/'COMMIT.json').relative_to(self.root)),'gate_uninterrupted':str((right/'models'/k.name/'COMMIT.json').relative_to(self.root)),'gate_interrupted_weights':str((left/'models'/k.name/'selected.npz').relative_to(self.root)),'gate_uninterrupted_weights':str((right/'models'/k.name/'selected.npz').relative_to(self.root)),'gate_interrupted_head':str((left/'models'/k.name/'EPOCH_HEAD.json').relative_to(self.root)),'gate_uninterrupted_head':str((right/'models'/k.name/'EPOCH_HEAD.json').relative_to(self.root)),'interrupted_account':str(remnants[0].relative_to(self.root)),'recovered_account':str(recovered.relative_to(self.root)),'recovered_account_commit':str(interrupted_commit.relative_to(self.root))}
   r={'gate_checkpoint':{'status':'pass','best_epoch':a['best_epoch'],'artifacts':{files[n]:sha(self.root/files[n]) for n in ('gate_interrupted','gate_uninterrupted','gate_interrupted_weights','gate_uninterrupted_weights','gate_interrupted_head','gate_uninterrupted_head')}},'pilot_account':{'status':'pass','prior_committed_sha256':expected,'artifacts':{files[n]:sha(self.root/files[n]) for n in ('interrupted_account','recovered_account','recovered_account_commit')}}}
   once(target,{'status':'pass','design_sha256':design,'canonical_accounts':8,'model_replay_sha256':sha(self.root/'pilot/MODEL_REPLAY.json'),'recovery':r})
  receipt4b.commit(self.root,step,prior,artifacts=['pilot/INTEGRATED_VERIFIED.json','pilot/MODEL_REPLAY.json'],metadata={'design_sha256':design},scientific_check=self._recovery_check)

def build(root,context,core):
 obj=Lifecycle(root,context,core)
 return {name:getattr(obj,name) for name in OPS},obj.check
