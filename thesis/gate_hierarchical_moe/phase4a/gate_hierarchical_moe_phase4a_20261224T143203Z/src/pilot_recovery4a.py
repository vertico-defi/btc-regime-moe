"""Isolated real-data interruption tests for the integrated Phase 4A pilot."""
import hashlib,json,os,subprocess,sys,time,uuid
from pathlib import Path
import numpy as np
import torch
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from training4a import design,fold_inputs,logits
from fit_core4a import fit
from pilot_models4a import digest_arrays

def _wait_marker(p,marker):
 until=time.monotonic()+120
 while time.monotonic()<until:
  if marker.is_file():return
  if p.poll() is not None:raise RuntimeError('isolated recovery child exited before interruption point')
  time.sleep(.1)
 raise RuntimeError('isolated recovery child did not reach interruption point')

def _stop_owned(p):
 if p.poll() is not None:raise RuntimeError('recovery child already exited')
 p.terminate()
 try:p.wait(timeout=10)
 except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
 if p.returncode==0:raise ValueError('recovery child did not interrupt')

def _state_hash(model):
 h=hashlib.sha256()
 for key,value in sorted(model.state_dict().items()):h.update(key.encode());h.update(np.ascontiguousarray(value.detach().numpy()).tobytes())
 return h.hexdigest()

def _fit_test(root,kind,condition,train,valid):
 kw={'condition':condition,'fingerprint':'isolated-real-pilot-recovery','max_epochs':3,'patience':20,'batch_size':512}
 full,meta=fit(1,42,kind,train,valid,checkpoint_dir=root/'full',**kw)
 try:fit(1,42,kind,train,valid,checkpoint_dir=root/'resume',interrupt_after=1,**kw)
 except InterruptedError:pass
 else:raise ValueError('fit interruption was not exercised')
 restarted,other=fit(1,42,kind,train,valid,checkpoint_dir=root/'resume',**kw)
 if meta!=other or _state_hash(full)!=_state_hash(restarted):raise ValueError('fit recovery differs')
 return {'status':'pass','selected_sha256':_state_hash(full),'best_epoch':meta['best_epoch'],'final_epoch':meta['final_epoch']}

def _interrupted_extract(marker,isolated):
 import pyarrow.parquet as pq
 import l1_extract4a_v2 as l1
 import feature_stage4a as fs
 original=pq.ParquetFile
 class Wrapped:
  def __init__(self,*a,**k):self.inner=original(*a,**k);self.reads=0
  def __getattr__(self,key):return getattr(self.inner,key)
  def read_row_group(self,*a,**k):
   self.reads+=1
   if self.reads==4:marker.write_text('inside source chunk after three groups');time.sleep(60)
   return self.inner.read_row_group(*a,**k)
 pq.ParquetFile=Wrapped;l1.ROOT=isolated;fs.ROOT=isolated;l1.run()

def _extract_test(root):
 import l1_extract4a_v2 as l1
 import feature_stage4a as fs
 root.mkdir(parents=True,exist_ok=False);marker=root/'in_chunk';childroot=root/'interrupted';childroot.mkdir()
 code='from pathlib import Path;from pilot_recovery4a import _interrupted_extract;_interrupted_extract(Path('+repr(str(marker))+'),Path('+repr(str(childroot))+'))'
 p=subprocess.Popen([sys.executable,'-B','-c',code],cwd=ROOT/'phase4a_runner/src',stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 try:_wait_marker(p,marker);_stop_owned(p)
 finally:
  if p.poll() is None:_stop_owned(p)
 if (childroot/'pilot/l1_one_day_v2_receipt.json').exists():raise ValueError('interrupted extraction committed')
 old_l1,old_fs=l1.ROOT,fs.ROOT
 try:
  l1.ROOT=childroot;fs.ROOT=childroot;res=l1.run()
 finally:l1.ROOT=old_l1;fs.ROOT=old_fs
 expected=json.loads((ROOT/'pilot/l1_one_day_v2_receipt.json').read_text())
 if res['projection_sha256']!=expected['projection_sha256'] or res['counts']!=expected['counts']:raise ValueError('extraction recovery differs from reference')
 return {'status':'pass','projection_sha256':res['projection_sha256'],'counts':res['counts']}

def _replay_inputs(policy):
 from grid4a import Grid
 from decimal4a import DecimalMidpoint
 from replay_stage4a import cutoff
 lo=1672531200000;year_end=1704067200000;pilot=json.loads((ROOT/'pilot/model_replay_component.json').read_text());end=lo+pilot['days']*86400000
 with np.load(ROOT/'forecasts/fold1_seed42/E.npz',allow_pickle=False) as z:
  cond,arm,screen=policy.split('|');idx=np.flatnonzero(z['timestamp']<end);t=z['timestamp'][idx];b=z['B'][idx];p=z[f'p_{cond}_{arm}'][idx]
 return lo,end,year_end,t,b,p,Grid().read(lo,end),DecimalMidpoint(),cutoff(1,42),pilot,arm,screen

def _interrupted_replay(marker,policy):
 import replay3d
 from replay4a import account
 lo,end,year_end,t,b,p,grid,exact,native,_,arm,screen=_replay_inputs(policy);original=replay3d._event
 def hook(*args):
  result=original(*args);marker.write_text('after first replay event');time.sleep(60);return result
 replay3d._event=hook
 account(t,b,p,np.ones(len(t),bool),native,screen,lo,end,grid,exact.direction,arm,guard_end=year_end)

def _replay_test(root):
 from replay4a import account
 root.mkdir(parents=True,exist_ok=False);marker=root/'in_replay';pilot=json.loads((ROOT/'pilot/model_replay_component.json').read_text())
 candidates=[key for key,v in pilot['accounts'].items() if v['trades']>0]
 if not candidates:raise ValueError('no filled pilot account available for recovery')
 policy=sorted(candidates)[0];code='from pathlib import Path;from pilot_recovery4a import _interrupted_replay;_interrupted_replay(Path('+repr(str(marker))+'),'+repr(policy)+')'
 p=subprocess.Popen([sys.executable,'-B','-c',code],cwd=ROOT/'phase4a_runner/src',stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 try:_wait_marker(p,marker);_stop_owned(p)
 finally:
  if p.poll() is None:_stop_owned(p)
 lo,end,year_end,t,b,prob,grid,exact,native,pilot,arm,screen=_replay_inputs(policy);out=account(t,b,prob,np.ones(len(t),bool),native,screen,lo,end,grid,exact.direction,arm,guard_end=year_end);h=digest_arrays(out)
 if h!=pilot['accounts'][policy]['account_sha256']:raise ValueError('restarted replay differs from uninterrupted pilot')
 return {'status':'pass','policy':policy,'account_sha256':h}

def run(banks):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('pilot recovery requires guard')
 _,dh=design();pilot=json.loads((ROOT/'pilot/model_replay_component.json').read_text())
 if pilot.get('status')!='pass_model_replay_component' or pilot.get('design_sha256')!=dh or pilot.get('canonical_accounts')!=22 or pilot.get('independent_sampled_rows',0)<32:raise ValueError('incomplete model pilot')
 root=ROOT/'pilot/recovery'/uuid.uuid4().hex;root.mkdir(mode=0o700,parents=True,exist_ok=False)
 try:
  extraction=_extract_test(root/'extraction')
  out,masks,sc,views=fold_inputs(1);y=out['y']
  def choose(mask):
   idx=np.flatnonzero(mask)[:1024]
   if len(idx)<512 or len(np.unique(y[idx]))!=2:raise ValueError('insufficient real recovery subset')
   return idx
  a,b=choose(masks['A_fit']),choose(masks['A_validation']);X=views['X3'][0]
  expert_test=_fit_test(root/'expert','E1','X3',(X[a],y[a]),(X[b],y[b]))
  a,b=choose(masks['B_fit']),choose(masks['B_validation']);X,H=views['X2'];za=logits(banks['B1'],X[a]);zb=logits(banks['B1'],X[b])
  gate_test=_fit_test(root/'gate','N','X2',(H[a],y[a],za),(H[b],y[b],zb))
  replay_test=_replay_test(root/'replay')
  recovery={'extraction':extraction,'expert_fit':expert_test,'neural_gate_fit':gate_test,'account_replay':replay_test}
  result={'status':'pass','design_sha256':dh,'canonical_accounts':22,'aliases':pilot['aliases'],'model_replay_sha256':sha(ROOT/'pilot/model_replay_component.json'),'recovery':recovery}
  atomic('pilot/INTEGRATED_VERIFIED.json',result);print(json.dumps({'phase':'integrated_pilot','status':'pass','recovery':list(recovery)}),flush=True);return result
 except BaseException as e:
  (root/'FAILED.txt').write_text(type(e).__name__+': '+str(e)+'\n');raise
