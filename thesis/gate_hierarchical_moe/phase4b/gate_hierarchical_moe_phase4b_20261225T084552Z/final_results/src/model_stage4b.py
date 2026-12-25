"""Transactional gate selection and frozen forecasts; caller authenticates all inputs."""
import hashlib,json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import gate_bridge,kernels4b
from epoch_store import EpochStore

def sha(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe or missing artifact '+str(path))
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def _read_json(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe or missing receipt '+str(path))
 return json.loads(path.read_bytes())
def _atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.uncommitted-')
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
  d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def _json(path,value):_atomic(path,(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode())
def _npz(path,arrays):
 if not isinstance(arrays,dict) or not arrays or any(np.asarray(v).dtype.hasobject for v in arrays.values()):raise ValueError('unsafe serialized arrays')
 path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.uncommitted-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez_compressed(f,**arrays);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
  d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def _preserve_uncommitted(*paths):
 for path in paths:
  if path.is_symlink():raise ValueError('unsafe uncommitted artifact')
  if path.exists():os.rename(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))
def _require_guard(guard):
 if not callable(guard) or guard() is not True:raise RuntimeError('verified guard required')
def _folder(root,key):
 root=Path(root).resolve(strict=True);p=root/'models'/key.name
 if p.resolve()!=p or root not in p.parents:raise ValueError('unsafe model destination')
 p.mkdir(parents=True,mode=0o700,exist_ok=True);return root,p

def fit_gate(root,key,train,design_sha,upstream_sha,guard,event=lambda x:None):
 _require_guard(guard)
 if key.inherited:raise ValueError('inherited models cannot be fitted')
 root,p=_folder(root,key);fp=gate_bridge.fingerprint(key,train['B_fit'],train['B_validation'],design_sha256=design_sha,upstream_sha256=upstream_sha)
 cp=p/'epochs';cp.mkdir(mode=0o700,exist_ok=True);store=EpochStore(root,cp,key,fp);state=store.load();head=p/'EPOCH_HEAD.json'
 if head.is_symlink():raise ValueError('unsafe checkpoint head')
 if head.exists():
  h=_read_json(head)
  if h.get('fingerprint')!=fp or h.get('key')!=key.name or not isinstance(h.get('epoch'),int):raise ValueError('checkpoint head identity')
  if h['epoch']==store.epoch:
   if h['sha256']!=store.head:raise ValueError('checkpoint head mismatch')
  elif h['epoch']==store.epoch-1:
   marker=_read_json(cp/f'epoch_{store.epoch:03d}.json')
   if marker['previous']!=h['sha256']:raise ValueError('checkpoint chain mismatch')
   _json(head,{'fingerprint':fp,'key':key.name,'epoch':store.epoch,'sha256':store.head})
  else:raise ValueError('checkpoint head gap')
 elif store.epoch:
  if store.epoch!=1:raise ValueError('missing checkpoint head')
  _json(head,{'fingerprint':fp,'key':key.name,'epoch':store.epoch,'sha256':store.head})
 marker=p/'COMMIT.json';selected=p/'selected.npz'
 if marker.is_symlink():raise ValueError('unsafe selected marker')
 if marker.exists():
  m=_read_json(marker)
  if m['fingerprint']!=fp or m['design_sha256']!=design_sha or m['upstream_sha256']!=upstream_sha or m['checkpoint_head']!=store.head or m['checkpoint_epoch']!=store.epoch or sha(selected)!=m['selected_sha256']:raise ValueError('selected gate receipt mismatch')
  with np.load(selected,allow_pickle=False) as z:weights={n:z[n].copy() for n in z.files}
  gate_bridge.restore_gate(key,weights)
  return m
 def save(epoch):
  _require_guard(guard);store.save(epoch);_json(head,{'fingerprint':fp,'key':key.name,'epoch':store.epoch,'sha256':store.head})
  event({'phase':'gate_fit','key':key.name,'epoch':store.epoch,'train_loss':epoch['history'][-1]['train_loss'],'validation_loss':epoch['history'][-1]['validation_loss'],'best_epoch':epoch['best_epoch']})
 net,info=kernels4b.fit_new(key,train,design_sha256=design_sha,upstream_sha256=upstream_sha,on_epoch=save,resume=state)
 _require_guard(guard);_preserve_uncommitted(selected);weights={n:v.detach().cpu().numpy().copy() for n,v in net.state_dict().items()};_npz(selected,weights)
 with np.load(selected,allow_pickle=False) as z:restored=gate_bridge.restore_gate(key,{n:z[n].copy() for n in z.files})
 for n,v in net.state_dict().items():
  if not np.array_equal(v.detach().numpy(),restored.state_dict()[n].detach().numpy()):raise ValueError('selected gate serialization')
 result={'status':'selected','key':key.name,'fingerprint':fp,'design_sha256':design_sha,'upstream_sha256':upstream_sha,'checkpoint_head':store.head,'checkpoint_epoch':store.epoch,'selected_sha256':sha(selected),'best_epoch':info['best_epoch'],'best_loss':info['best_loss'],'final_epoch':info['final_epoch'],'history':info['history'],'updates':info['updates'],'cap_hit':info['cap_hit']}
 _json(marker,result);return result

def forecast(root,key,train,E,calibrate,bindings,guard):
 _require_guard(guard);root,p=_folder(root,key);marker=p/'COMMIT.json';m=_read_json(marker)
 if m['key']!=key.name or sha(p/'selected.npz')!=m['selected_sha256']:raise ValueError('selected gate integrity')
 with np.load(p/'selected.npz',allow_pickle=False) as z:weights={n:z[n].copy() for n in z.files}
 target=Path(root)/'forecasts'/key.name;commit=target/'COMMIT.json';arr=target/'forecast.npz';cal=target/'calibration.json'
 spec={'key':key.name,'model_commit_sha256':sha(marker),'bindings':bindings}
 if commit.is_symlink():raise ValueError('unsafe forecast marker')
 if commit.exists():
  c=_read_json(commit)
  if c['spec']!=spec or c['forecast_sha256']!=sha(arr) or c['calibration_sha256']!=sha(cal):raise ValueError('forecast receipt mismatch')
  return c
 data,sc=kernels4b.forecast_new(key,weights,train,E,calibrate)
 _require_guard(guard);_preserve_uncommitted(arr,cal);_npz(arr,dict(timestamp=data['timestamp'],B=data['B'],weights=data['weights'],p=data['p'],joint=data['joint'],C_timestamp=train['C'].t,C_p=sc['p'],C_y=train['C'].y))
 _json(cal,sc['calibration']);out={'status':'pass','spec':spec,'forecast_sha256':sha(arr),'calibration_sha256':sha(cal),'E_labels_accessed':False};_json(commit,out);return out
